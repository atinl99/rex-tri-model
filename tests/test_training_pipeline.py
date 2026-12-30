from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

from rex_tri.config import ROLES
from rex_tri.language import LANGUAGE_DIRECTIVES

ROOT = Path(__file__).resolve().parents[1]


def _load_module(name: str, relative_path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {relative_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


train_lora = _load_module("rex_tri_train_lora_under_test", "training/train_lora.py")
merge_adapter = _load_module("rex_tri_merge_adapter_under_test", "training/merge_adapter.py")
evaluate_adapter = _load_module(
    "rex_tri_evaluate_adapter_under_test", "training/evaluate_adapter.py"
)
upload_adapter = _load_module(
    "rex_tri_upload_adapter_under_test", "training/upload_adapter.py"
)


class FakeCausalTokenizer:
    """Minimal chat template with the same prefix property as real templates."""

    def apply_chat_template(
        self,
        messages,
        *,
        tokenize=True,
        add_generation_prompt=False,
        return_dict=False,
    ):
        assert tokenize is True
        ids: list[int] = []
        for message in messages:
            role = message["role"]
            content = message["content"]
            if role == "system":
                ids.append(10)
            elif role == "user":
                ids.append(11)
            elif role == "assistant":
                # Assistant turns start with the same header token that
                # add_generation_prompt appends.
                ids.append(99)
            ids.extend((ord(ch) % 40) + 1 for ch in content)
            if role != "assistant":
                ids.append(0)
            else:
                ids.append(0)
        if add_generation_prompt:
            ids.append(99)
        if return_dict:
            return {"input_ids": [ids]}
        return ids


class FakeVisionTokenizer:
    """String chat renderer + plain tokenizer, like Qwen2.5-VL's tokenizer."""

    @staticmethod
    def render(messages, add_generation_prompt):
        parts = [f"<|{m['role']}|>{m['content']}<|end|>" for m in messages]
        if add_generation_prompt:
            parts.append("<|assistant|>")
        return "".join(parts)

    def __call__(self, text, *, add_special_tokens=True):
        assert add_special_tokens is False
        return {"input_ids": [ord(ch) % 50 + 1 for ch in text]}

    def apply_chat_template(
        self, messages, *, tokenize=True, add_generation_prompt=False, return_dict=False
    ):
        text = self.render(messages, add_generation_prompt)
        if not tokenize:
            return text
        ids = [ord(ch) % 50 + 1 for ch in text]
        return {"input_ids": [ids]} if return_dict else ids


class FakeVisionProcessor:
    """Mirrors transformers 4.x ProcessorMixin: tokenize=True crashes on str content."""

    def __init__(self):
        self.tokenizer = FakeVisionTokenizer()
        self.tokenize_true_calls = 0

    def apply_chat_template(
        self, messages, *, tokenize=False, add_generation_prompt=False
    ):
        if tokenize:
            self.tokenize_true_calls += 1
            for message in messages:
                for content in message["content"]:
                    content["type"]  # TypeError for plain-string content
        return self.tokenizer.render(messages, add_generation_prompt)


class SeedDatasetTests(unittest.TestCase):
    def test_seed_files_load_with_expected_roles_and_languages(self):
        expected = {
            "coder": "coder_seed.jsonl",
            "reasoner": "reasoner_seed.jsonl",
            "output": "output_seed.jsonl",
        }
        expected_counts = {"coder": 12, "reasoner": 12, "output": 11}
        for role, filename in expected.items():
            rows = train_lora.load_rows(str(ROOT / "datasets" / filename))
            self.assertEqual(len(rows), expected_counts[role], filename)
            self.assertTrue(all(row["role"] == role for row in rows))
            langs = {row["lang"] for row in rows}
            self.assertEqual(langs, {"hi", "hinglish"}, filename)
            for row in rows:
                self.assertTrue(row["instruction"])
                self.assertTrue(row["output"])

    def test_output_seed_matches_runtime_synthesis_prompt(self):
        rows = train_lora.load_rows(str(ROOT / "datasets" / "output_seed.jsonl"))
        for row in rows:
            self.assertTrue(row["instruction"].startswith("### User request\n"))
            self.assertIn("\n\n### Specialist outputs\n", row["instruction"])
            self.assertTrue(
                row["instruction"].endswith("Write the final, user-facing answer now.")
            )
            self.assertEqual(row["input"], "")
            request = row["instruction"].split("\n\n### Specialist outputs\n", 1)[0]
            self.assertGreater(len(request.split("\n", 1)[1].strip()), 5)

    def test_seed_instructions_keep_expected_scripts_and_no_mojibake(self):
        devanagari = re.compile(r"[\u0900-\u097f]")
        for filename in ("coder_seed.jsonl", "reasoner_seed.jsonl", "output_seed.jsonl"):
            rows = train_lora.load_rows(str(ROOT / "datasets" / filename))
            for row in rows:
                for field in ("instruction", "input", "output"):
                    self.assertNotIn("\ufffd", row[field], filename)
                    self.assertNotIn("??", row[field], filename)
                if row["lang"] == "hi":
                    self.assertRegex(row["instruction"], devanagari, filename)
                    self.assertRegex(row["output"], devanagari, filename)
                else:
                    self.assertEqual(row["lang"], "hinglish", filename)
                    self.assertNotRegex(row["instruction"], devanagari, filename)
                    self.assertNotRegex(row["output"], devanagari, filename)

    def test_smoke_prompts_are_valid_role_tagged_and_disjoint_from_seeds(self):
        devanagari = re.compile(r"[\u0900-\u097f]")
        prompts_path = str(ROOT / "datasets" / "smoke_prompts.jsonl")
        raw_lines = Path(prompts_path).read_text(encoding="utf-8")
        self.assertNotIn("\ufffd", raw_lines)
        for role in ("coder", "reasoner", "output"):
            seed_rows = train_lora.load_rows(
                str(ROOT / "datasets" / f"{role}_seed.jsonl")
            )
            seed_keys = {(r["instruction"], r["input"]) for r in seed_rows}
            prompts = evaluate_adapter.load_prompt_rows(prompts_path, role)
            self.assertGreaterEqual(len(prompts), 2, role)
            self.assertEqual({p["lang"] for p in prompts}, {"hi", "hinglish"}, role)
            for prompt in prompts:
                self.assertNotIn((prompt["instruction"], prompt["input"]), seed_keys)
                if prompt["lang"] == "hi":
                    self.assertRegex(prompt["instruction"], devanagari)
                else:
                    self.assertNotRegex(prompt["instruction"], devanagari)
                if role == "output":
                    self.assertTrue(
                        prompt["instruction"].startswith("### User request\n")
                    )
                    self.assertTrue(
                        prompt["instruction"].endswith(
                            "Write the final, user-facing answer now."
                        )
                    )

    def test_invalid_dataset_rows_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.jsonl"
            path.write_text('{"instruction": "", "output": "ok"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                train_lora.load_rows(str(path))
            path.write_text("not json\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                train_lora.load_rows(str(path))
            path.write_text('{"instruction": "q", "output": "a", "input": 3, "lang": "en"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                train_lora.load_rows(str(path))
            path.write_text('{"instruction": "q", "output": "a"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                train_lora.load_rows(str(path))
            path.write_text('{"instruction": "q", "output": "a", "lang": "fr"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                train_lora.load_rows(str(path))
            with self.assertRaises(ValueError):
                train_lora.load_rows(str(Path(tmp) / "missing.jsonl"))

    def test_role_defaults_match_runtime_config(self):
        for role, config in ROLES.items():
            self.assertEqual(train_lora.ROLE_DEFAULTS[role][0], config.base_model)
            self.assertEqual(train_lora.ROLE_SYSTEM_PROMPTS[role], config.system_prompt)
            self.assertEqual(merge_adapter.ROLE_DEFAULTS[role][0], config.base_model)
        self.assertEqual(train_lora.LANGUAGE_DIRECTIVES, LANGUAGE_DIRECTIVES)

    def test_system_prompt_for_matches_runtime_directive_format(self):
        for lang, directive in LANGUAGE_DIRECTIVES.items():
            prompt = train_lora.system_prompt_for("coder", lang)
            self.assertEqual(
                prompt,
                f"{ROLES['coder'].system_prompt}\n\nLanguage instruction: {directive}",
            )
        self.assertEqual(
            train_lora.system_prompt_for("output", "unknown"),
            ROLES["output"].system_prompt,
        )


class SplitAndExampleTests(unittest.TestCase):
    def setUp(self):
        self.rows = train_lora.load_rows(str(ROOT / "datasets" / "coder_seed.jsonl"))

    def test_split_is_deterministic_and_respects_eval_ratio(self):
        train_a, eval_a = train_lora.validate_and_split(
            self.rows, "coder", seed=7, eval_ratio=0.2, min_rows=8
        )
        train_b, eval_b = train_lora.validate_and_split(
            self.rows, "coder", seed=7, eval_ratio=0.2, min_rows=8
        )
        self.assertEqual(train_a, train_b)
        self.assertEqual(eval_a, eval_b)
        self.assertEqual(len(eval_a), 2)
        self.assertEqual(len(train_a), 10)
        self.assertFalse(set(map(str, train_a)) & set(map(str, eval_a)))

    def test_split_with_zero_eval_ratio(self):
        train_rows, eval_rows = train_lora.validate_and_split(
            self.rows, "coder", seed=7, eval_ratio=0.0, min_rows=8
        )
        self.assertEqual(len(train_rows), 12)
        self.assertEqual(eval_rows, [])

    def test_validation_rejects_wrong_role_declared_role_duplicates_and_small_data(self):
        wrong_role = [dict(row, role="output") for row in self.rows[:8]]
        with self.assertRaises(ValueError):
            train_lora.validate_and_split(
                wrong_role, "coder", seed=1, eval_ratio=0.1, min_rows=8
            )
        duplicate = [dict(self.rows[0]), dict(self.rows[0])] + self.rows[1:8]
        with self.assertRaises(ValueError):
            train_lora.validate_and_split(
                duplicate, "coder", seed=1, eval_ratio=0.1, min_rows=8
            )
        with self.assertRaises(ValueError):
            train_lora.validate_and_split(
                self.rows[:5], "coder", seed=1, eval_ratio=0.1, min_rows=8
            )

    def test_build_messages_includes_input_and_system_prompt(self):
        row = {
            "instruction": "Do the task",
            "input": "Extra context",
            "output": "Done",
            "lang": "en",
            "role": "coder",
        }
        messages = train_lora.build_messages(row, "SYSTEM")
        self.assertEqual(messages[0], {"role": "system", "content": "SYSTEM"})
        self.assertEqual(messages[1]["content"], "Do the task\n\nExtra context")
        self.assertEqual(messages[2], {"role": "assistant", "content": "Done"})

    def test_encode_pair_masks_prompt_tokens(self):
        row = {"instruction": "Name", "input": "", "output": "REX", "lang": "en", "role": "coder"}
        messages = train_lora.build_messages(row, "DEF")
        prompt_ids, full_ids, labels = train_lora.encode_pair(
            FakeCausalTokenizer(), messages, is_processor=False
        )
        self.assertEqual(full_ids[: len(prompt_ids)], prompt_ids)
        self.assertEqual(labels[: len(prompt_ids)], [-100] * len(prompt_ids))
        self.assertEqual(labels[len(prompt_ids):], full_ids[len(prompt_ids):])
        self.assertTrue(all(label != -100 for label in labels[len(prompt_ids):]))

    def test_encode_pair_processor_path_avoids_tokenize_true_on_string_content(self):
        row = {"instruction": "Name", "input": "", "output": "REX", "lang": "en", "role": "reasoner"}
        messages = train_lora.build_messages(row, "DEF")
        processor = FakeVisionProcessor()
        with self.assertRaises(TypeError):
            processor.apply_chat_template(messages, tokenize=True)
        prompt_ids, full_ids, labels = train_lora.encode_pair(
            processor, messages, is_processor=True
        )
        self.assertEqual(processor.tokenize_true_calls, 1)
        self.assertEqual(full_ids[: len(prompt_ids)], prompt_ids)
        self.assertEqual(labels[: len(prompt_ids)], [-100] * len(prompt_ids))
        self.assertEqual(labels[len(prompt_ids):], full_ids[len(prompt_ids):])
        self.assertEqual(len(labels), len(full_ids))
        self.assertTrue(prompt_ids)
        features, skipped = train_lora.build_examples(
            [row], processor, "reasoner", max_length=1024, is_processor=True
        )
        self.assertEqual(skipped, 0)
        self.assertEqual(len(features), 1)
        self.assertEqual(processor.tokenize_true_calls, 1)

    def test_coerce_token_ids_accepts_plain_mapping_nested_and_tensor_like(self):
        class FakeTensor:
            def tolist(self):
                return [[6, 7, 8]]

        self.assertEqual(train_lora.coerce_token_ids([1, 2, 3]), [1, 2, 3])
        self.assertEqual(
            train_lora.coerce_token_ids({"input_ids": [4, 5], "attention_mask": [1, 1]}),
            [4, 5],
        )
        self.assertEqual(train_lora.coerce_token_ids({"input_ids": [[4, 5]]}), [4, 5])
        self.assertEqual(train_lora.coerce_token_ids(FakeTensor()), [6, 7, 8])

    def test_trainer_keyword_arguments_match_transformers_api(self):
        tree = ast.parse(
            (ROOT / "training" / "train_lora.py").read_text(encoding="utf-8")
        )
        calls: dict[str, set[str]] = {}
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = None
            if isinstance(node.func, ast.Name):
                name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                name = node.func.attr
            if name in {"TrainingArguments", "Trainer"}:
                calls[name] = {kw.arg for kw in node.keywords if kw.arg}
        # Regression: transformers rejects label_names on Trainer.__init__; it
        # belongs on TrainingArguments (seen in the 2026-12-27 Kaggle run).
        self.assertIn("TrainingArguments", calls)
        self.assertIn("Trainer", calls)
        self.assertIn("label_names", calls["TrainingArguments"])
        self.assertNotIn("label_names", calls["Trainer"])

    def test_build_examples_truncates_and_skips_too_long_rows(self):
        rows = [
            {"instruction": "Short question", "input": "", "output": "Short answer", "lang": "en", "role": "coder"},
            {"instruction": "Another one", "input": "", "output": "Second answer", "lang": "en", "role": "coder"},
        ]
        features, skipped = train_lora.build_examples(
            rows,
            FakeCausalTokenizer(),
            "coder",
            max_length=1024,
            is_processor=False,
        )
        self.assertEqual(skipped, 0)
        self.assertEqual(len(features), 2)
        for feature in features:
            self.assertEqual(len(feature["input_ids"]), len(feature["labels"]))
            self.assertEqual(len(feature["input_ids"]), len(feature["attention_mask"]))
            self.assertTrue(all(mask == 1 for mask in feature["attention_mask"]))
            self.assertTrue(any(label != -100 for label in feature["labels"]))

        tiny_features, tiny_skipped = train_lora.build_examples(
            rows,
            FakeCausalTokenizer(),
            "coder",
            max_length=5,
            is_processor=False,
        )
        self.assertEqual(tiny_features, [])
        self.assertEqual(tiny_skipped, 2)


class CliTests(unittest.TestCase):
    def test_dry_run_works_for_all_three_roles(self):
        expected_models = {
            "coder": "Qwen/Qwen2.5-Coder-3B-Instruct",
            "reasoner": "Qwen/Qwen2.5-VL-3B-Instruct",
            "output": "meta-llama/Llama-3.2-3B-Instruct",
        }
        for role, model_id in expected_models.items():
            buffer = io.StringIO()
            data = ROOT / "datasets" / f"{role}_seed.jsonl"
            with contextlib.redirect_stdout(buffer):
                code = train_lora.main(
                    [
                        "--role", role,
                        "--data", str(data),
                        "--output", "unused-in-dry-run",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            plan = json.loads(buffer.getvalue())
            self.assertEqual(plan["role"], role)
            self.assertEqual(plan["model_id"], model_id)
            self.assertEqual(plan["train_rows"] + plan["eval_rows"], 12 if role != "output" else 11)
            self.assertEqual(plan["by_lang"], {"hi": 6, "hinglish": 6} if role != "output" else {"hi": 6, "hinglish": 5})

    def test_non_dry_run_refuses_non_empty_output_before_ml_imports(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "existing.txt").write_text("x", encoding="utf-8")
            with self.assertRaises(SystemExit) as ctx:
                train_lora.main(
                    [
                        "--role", "coder",
                        "--data", str(ROOT / "datasets" / "coder_seed.jsonl"),
                        "--output", tmp,
                    ]
                )
            self.assertIn("new or empty", str(ctx.exception))

    def test_ml_scripts_disable_tensorflow_before_transformers_imports(self):
        for rel in (
            "training/merge_adapter.py",
            "training/train_lora.py",
            "training/evaluate_adapter.py",
        ):
            src = (ROOT / rel).read_text(encoding="utf-8")
            tf_idx = src.index('os.environ.setdefault("USE_TF", "0")')
            torch_idx = src.index('os.environ.setdefault("USE_TORCH", "1")')
            ml_indices = [
                index
                for marker in ("import torch", "from transformers", "from peft")
                if (index := src.find(marker)) != -1
            ]
            self.assertTrue(ml_indices, rel)
            first_ml = min(ml_indices)
            self.assertLess(tf_idx, first_ml, rel)
            self.assertLess(torch_idx, first_ml, rel)

    def test_vision_gguf_export_is_rejected_before_ml_imports(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            with self.assertRaises(SystemExit) as ctx:
                merge_adapter.main(
                    [
                        "--role", "reasoner",
                        "--adapter", "some/adapter",
                        "--output", str(out),
                        "--llama-repo", str(Path(tmp) / "llama.cpp"),
                    ]
                )
            self.assertIn("not automated", str(ctx.exception))
            self.assertFalse(out.exists())

    def test_merge_parse_args_keep_f16_flag(self):
        base = ["--role", "coder", "--adapter", "a/b", "--output", "out"]
        self.assertFalse(merge_adapter.parse_args(base).keep_f16_gguf)
        self.assertTrue(merge_adapter.parse_args(base + ["--keep-f16-gguf"]).keep_f16_gguf)
        self.assertEqual(merge_adapter.parse_args(base).max_shard_size, "2GB")
        self.assertEqual(
            merge_adapter.parse_args(base + ["--max-shard-size", "1GB"]).max_shard_size,
            "1GB",
        )
        self.assertFalse(merge_adapter.parse_args(base).clear_base_cache)
        self.assertTrue(
            merge_adapter.parse_args(base + ["--clear-base-cache"]).clear_base_cache
        )

    def test_evaluate_adapter_pure_helpers(self):
        rows = train_lora.load_rows(str(ROOT / "datasets" / "coder_seed.jsonl"))
        holdout = evaluate_adapter.select_holdout_rows(rows, "coder")
        self.assertEqual(len(holdout), 1)
        all_rows = evaluate_adapter.select_holdout_rows(rows, "coder", all_rows=True, limit=3)
        self.assertEqual(len(all_rows), 3)
        messages = evaluate_adapter.build_generation_messages(
            {"instruction": "Q", "input": "I", "lang": "hinglish"}, "coder"
        )
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[1]["content"], "Q\n\nI")
        self.assertIn("Do not use Devanagari", messages[0]["content"])
        causal_ids = evaluate_adapter.encode_generation_prompt(
            FakeCausalTokenizer(), messages, is_processor=False
        )
        self.assertTrue(causal_ids and all(isinstance(t, int) for t in causal_ids))
        processor = FakeVisionProcessor()
        vision_ids = evaluate_adapter.encode_generation_prompt(
            processor, messages, is_processor=True
        )
        self.assertEqual(processor.tokenize_true_calls, 0)
        expected_ids = [
            ord(ch) % 50 + 1
            for ch in FakeVisionTokenizer.render(messages, True)
        ]
        self.assertEqual(vision_ids, expected_ids)
        summary = evaluate_adapter.summarize_generations(
            [
                {"lang": "hi", "generated": "नमस्ते"},
                {"lang": "hinglish", "generated": "Hello"},
                {"lang": "hinglish", "generated": "नमस्ते"},
            ]
        )
        self.assertEqual(summary["total_generations"], 3)
        self.assertEqual(summary["empty_generations"], 0)
        self.assertEqual(summary["by_lang"], {"hi": 1, "hinglish": 2})
        self.assertEqual(
            summary["rows_with_devanagari_by_lang"], {"hi": 1, "hinglish": 1}
        )

    def test_model_card_mentions_license_and_serving_for_each_role(self):
        expected_serving = {
            "coder": "model-q4_k_m.gguf",
            "reasoner": "vision-capable runtime",
            "output": "model-q4_k_m.gguf",
        }
        expected_license = {
            "coder": "Qwen Research License",
            "reasoner": "Qwen Research License",
            "output": "Llama 3.2 Community Licence",
        }
        for role, config in ROLES.items():
            card = merge_adapter.build_model_card(role, config.base_model, "my-org/adapter")
            self.assertIn(config.base_model, card)
            self.assertIn("my-org/adapter", card)
            self.assertIn(expected_serving[role], card)
            self.assertIn(expected_license[role], card)
            self.assertTrue(card.startswith("---\nbase_model: "))
        apache_card = merge_adapter.build_model_card(
            "output", "Qwen/Qwen2.5-1.5B-Instruct", "my-org/adapter"
        )
        self.assertIn("Apache-2.0", apache_card)
        self.assertNotIn("Llama 3.2 Community Licence", apache_card)

    def test_upload_adapter_card_is_honest_and_licence_aware(self):
        coder = upload_adapter.build_adapter_card(
            "coder",
            "Qwen/Qwen2.5-Coder-3B-Instruct",
            "my-org/qwen-coder-3b-hindi-adapter",
            {
                "train_rows": 11,
                "steps": 120,
                "train_metrics": {"train_loss": 1.23, "train_runtime": 600.0},
                "eval_metrics": {"eval_loss": 1.45},
                "note": "seed smoke run",
            },
        )
        self.assertTrue(coder.startswith("---\nbase_model: Qwen/Qwen2.5-Coder-3B-Instruct\n"))
        self.assertIn("library_name: peft", coder)
        self.assertIn("license: other", coder)
        self.assertIn("license_name: qwen-research", coder)
        self.assertIn("Qwen Research License", coder)
        self.assertIn("PeftModel.from_pretrained", coder)
        self.assertIn("train_loss=1.23", coder)
        self.assertIn("`eval_loss`: 1.45", coder)
        self.assertIn("Smoke-test data, not a quality claim", coder)
        self.assertIn("my-org/qwen-coder-3b-hindi-adapter", coder)
        self.assertNotIn("atinl99", coder.lower())

        apache = upload_adapter.build_adapter_card(
            "output",
            "Qwen/Qwen2.5-1.5B-Instruct",
            "my-org/qwen-output-15b-hindi-adapter",
        )
        self.assertIn("license: apache-2.0", apache)
        self.assertIn("Apache-2.0", apache)
        self.assertNotIn("qwen-research", apache)
        self.assertNotIn("llama3.2", apache)

        reasoner = upload_adapter.build_adapter_card(
            "reasoner", "Qwen/Qwen2.5-VL-3B-Instruct", "my-org/qwen25-vl-3b-hindi-adapter"
        )
        self.assertIn("text-only LoRA", reasoner)
        self.assertIn("vision tower was not fine-tuned", reasoner)
        self.assertIn("AutoModelForImageTextToText", reasoner)
        self.assertIn("AutoProcessor.from_pretrained", reasoner)
        self.assertNotIn("AutoModelForCausalLM", reasoner)

        llama = upload_adapter.build_adapter_card(
            "output",
            "meta-llama/Llama-3.2-3B-Instruct",
            "my-org/llama-output-3b-hindi-adapter",
        )
        self.assertIn("license: llama3.2", llama)
        self.assertIn("Llama 3.2 Community Licence", llama)

    def test_upload_adapter_dry_run_and_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            adapter_dir = Path(tmp) / "adapter"
            adapter_dir.mkdir()
            (adapter_dir / "adapter_config.json").write_text("{}", encoding="utf-8")
            metrics = Path(tmp) / "metrics.json"
            metrics.write_text(
                json.dumps({"train_rows": 11, "steps": 120}), encoding="utf-8"
            )
            card_out = Path(tmp) / "card.md"
            code = upload_adapter.main(
                [
                    "--role", "coder",
                    "--adapter-dir", str(adapter_dir),
                    "--metrics", str(metrics),
                    "--repo-id", "my-org/qwen-coder-3b-hindi-adapter",
                    "--dry-run",
                    "--card-out", str(card_out),
                ]
            )
            self.assertEqual(code, 0)
            text = card_out.read_text(encoding="utf-8")
            self.assertIn("`steps`: 120", text)
            self.assertIn("my-org/qwen-coder-3b-hindi-adapter", text)

            empty_dir = Path(tmp) / "empty"
            empty_dir.mkdir()
            with self.assertRaises(SystemExit):
                upload_adapter.main(
                    [
                        "--role", "coder",
                        "--adapter-dir", str(empty_dir),
                        "--repo-id", "my-org/x",
                        "--dry-run",
                    ]
                )
            with self.assertRaises(SystemExit):
                upload_adapter.main(
                    [
                        "--role", "coder",
                        "--adapter-dir", str(adapter_dir),
                        "--repo-id", "not-a-repo-id",
                        "--dry-run",
                    ]
                )

    def test_quantize_bin_requires_llama_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit) as ctx:
                merge_adapter.main(
                    [
                        "--role", "coder",
                        "--adapter", "some/adapter",
                        "--output", str(Path(tmp) / "out"),
                        "--quantize-bin", str(Path(tmp) / "llama-quantize"),
                    ]
                )
            self.assertIn("--llama-repo", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
