"""Tests for the v2 synthetic data builder and deterministic eval scorer."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "training") not in sys.path:
    sys.path.insert(0, str(ROOT / "training"))

import build_synth_data as synth  # noqa: E402
import score_eval as scorer  # noqa: E402
import train_lora  # noqa: E402


class SynthDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.manifest = synth.build_all(cls.out, instances_per_template=6)
        cls.eval_prompts = scorer.load_jsonl(cls.out / "eval_prompts.jsonl")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_manifest_counts_and_verification(self):
        m = self.manifest
        self.assertTrue(m["synthetic"])
        self.assertFalse(m["native_speaker_reviewed"])
        self.assertEqual(m["coder_verification"]["python_tasks_verified"], 50)
        self.assertEqual(m["coder_verification"]["sql_tasks_verified"], 7)
        self.assertEqual(m["coder_verification"]["debug_tasks_verified"], 4)
        self.assertEqual(m["files"]["coder_synth.jsonl"]["rows"], 354)
        self.assertEqual(m["files"]["reasoner_synth.jsonl"]["rows"], 408)
        self.assertEqual(m["files"]["output_synth.jsonl"]["rows"], 583)
        self.assertEqual(m["files"]["eval_prompts.jsonl"]["rows"], 90)

    def test_generated_files_load_with_train_lora(self):
        for role in ("coder", "reasoner", "output"):
            rows = train_lora.load_rows(str(self.out / f"{role}_synth.jsonl"))
            self.assertEqual({row["lang"] for row in rows}, {"hi", "hinglish", "en"})
            self.assertEqual({row["role"] for row in rows}, {role})
            for row in rows:
                self.assertTrue(row["instruction"])
                self.assertTrue(row["output"])

    def test_language_script_purity_and_no_mojibake(self):
        for role in ("coder", "reasoner", "output"):
            rows = train_lora.load_rows(str(self.out / f"{role}_synth.jsonl"))
            for row in rows:
                joined = row["instruction"] + "\n" + row["output"]
                self.assertNotIn("\ufffd", joined)
                has_dev = bool(synth.DEVANAGARI_RE.search(joined))
                if row["lang"] == "hi":
                    self.assertTrue(
                        synth.DEVANAGARI_RE.search(row["instruction"]),
                        f"hi row lacks Devanagari: {row['instruction'][:60]}",
                    )
                else:
                    self.assertFalse(
                        has_dev,
                        f"{role} {row['lang']} row has Devanagari: {joined[:80]}",
                    )

    def test_output_rows_use_runtime_prompt_format(self):
        rows = train_lora.load_rows(str(self.out / "output_synth.jsonl"))
        direct = [row for row in rows if "(no specialist notes;" in row["instruction"]]
        self.assertGreaterEqual(len(direct), 21)
        for row in rows:
            text = row["instruction"]
            self.assertIn("### User request\n", text)
            self.assertIn("### Specialist outputs\n", text)
            self.assertTrue(text.endswith("Write the final, user-facing answer now."))

    def test_eval_prompts_are_role_tagged_unique_and_checked(self):
        prompts = self.eval_prompts
        self.assertEqual(len(prompts), 90)
        seen = set()
        for role in ("coder", "reasoner", "output"):
            role_prompts = [p for p in prompts if p["role"] == role]
            self.assertEqual(len(role_prompts), 30)
            self.assertEqual(
                {p["lang"] for p in role_prompts}, {"hi", "hinglish", "en"}
            )
            for prompt in role_prompts:
                self.assertIn(
                    prompt["check"]["type"],
                    {"code_python", "code_sql", "number", "keywords", "contains"},
                )
                key = (prompt["role"], prompt["instruction"])
                self.assertNotIn(key, seen)
                seen.add(key)
        for role in ("coder", "reasoner", "output"):
            train_rows = train_lora.load_rows(str(self.out / f"{role}_synth.jsonl"))
            train_instructions = {row["instruction"] for row in train_rows}
            for prompt in (p for p in prompts if p["role"] == role):
                self.assertNotIn(prompt["instruction"], train_instructions)

    def test_eval_prompts_include_each_check_type_per_role(self):
        types_by_role = {
            role: {p["check"]["type"] for p in self.eval_prompts if p["role"] == role}
            for role in ("coder", "reasoner", "output")
        }
        self.assertEqual(types_by_role["coder"], {"code_python", "code_sql"})
        self.assertEqual(types_by_role["reasoner"], {"number", "keywords"})
        self.assertEqual(types_by_role["output"], {"contains", "keywords"})


class ScorerTests(unittest.TestCase):
    def test_script_ok(self):
        self.assertTrue(scorer.script_ok("यह एक उत्तर है", "hi"))
        self.assertFalse(scorer.script_ok("यह एक उत्तर है", "hinglish"))
        self.assertTrue(scorer.script_ok("Ye ek jawab hai", "hinglish"))
        self.assertFalse(scorer.script_ok("यह उत्तर", "en"))
        self.assertTrue(scorer.script_ok("This is an answer", "en"))

    def test_degenerate_detection(self):
        self.assertTrue(scorer.is_degenerate("hello " * 30))
        self.assertTrue(
            scorer.is_degenerate("line one repeated text\nline one repeated text\nline one repeated text")
        )
        self.assertFalse(
            scorer.is_degenerate(
                "Pehle unit price nikalo, phir total multiply karo aur final answer likho."
            )
        )
        # Normal Hindi explanations with repeated Devanagari function words
        # (e.g. "हैं जबकि ... में") must not fake repeated n-grams.
        hindi = (
            "Python में list और tuple में इसलिए अंतर है:\n"
            "1. list में elements order-dependent होते हैं जबकि tuple में order-independent होते हैं।\n"
            "2. list में size fixed होता है जबकि tuple में size variable होता है।\n"
            "3. list में insert, remove और append चरण चल सकते हैं जबकि tuple में चरण नहीं।\n"
            "4. list में elements mutable होते हैं जबकि tuple में immutable होते हैं।"
        )
        self.assertFalse(scorer.is_degenerate(hindi))

    def test_python_check_pass_and_fail(self):
        gen = "Here is the code:\n```python\ndef add(a, b):\n    return a + b\n```\nDone."
        ok, _detail = scorer.evaluate_check(
            {"type": "code_python", "tests": "assert add(2, 3) == 5"}, gen
        )
        self.assertTrue(ok)
        bad = "```python\ndef add(a, b):\n    return a - b\n```"
        ok, _detail = scorer.evaluate_check(
            {"type": "code_python", "tests": "assert add(2, 3) == 5"}, bad
        )
        self.assertFalse(ok)

    def test_python_check_timeout(self):
        gen = "```python\ndef spin():\n    while True:\n        pass\n```"
        ok, detail = scorer.run_python_check("def spin():\n    while True:\n        pass", "spin()", timeout=0.5)
        self.assertFalse(ok)
        self.assertIn("timeout", detail)

    def test_sql_check_pass_and_fail(self):
        setup = "CREATE TABLE t (x INTEGER);\nINSERT INTO t VALUES (1),(2),(3);"
        check = {"type": "code_sql", "setup": setup, "expected": [[2], [3]]}
        ok, _ = scorer.evaluate_check(
            check, "```sql\nSELECT x FROM t WHERE x > 1 ORDER BY x;\n```"
        )
        self.assertTrue(ok)
        ok, _ = scorer.evaluate_check(check, "```sql\nSELECT x FROM t;\n```")
        self.assertFalse(ok)

    def test_number_and_keyword_checks(self):
        ok, _ = scorer.evaluate_check(
            {"type": "number", "expected": "96"}, "1 kg = 12 rupees\n8 kg = 96 rupees."
        )
        self.assertTrue(ok)
        ok, _ = scorer.evaluate_check(
            {"type": "number", "expected": "96"}, "Answer is 69."
        )
        self.assertFalse(ok)
        ok, _ = scorer.evaluate_check(
            {"type": "keywords", "all": [], "any": ["TLS", "encryption"]},
            "HTTPS uses TLS for security.",
        )
        self.assertTrue(ok)
        ok, _ = scorer.evaluate_check(
            {"type": "keywords", "all": ["tuple"], "any": []},
            "A list is mutable.",
        )
        self.assertFalse(ok)

    def test_score_prompts_aggregation(self):
        prompts = [
            {
                "role": "reasoner",
                "lang": "hinglish",
                "instruction": "Solve 5x + 2 = 17.",
                "input": "",
                "check": {"type": "number", "expected": "3"},
            },
            {
                "role": "reasoner",
                "lang": "hi",
                "instruction": "HTTP vs HTTPS?",
                "input": "",
                "check": {"type": "keywords", "all": [], "any": ["TLS"]},
            },
        ]
        generations = [
            {
                "lang": "hinglish",
                "instruction": "Solve 5x + 2 = 17.",
                "generated": "5x = 15, isliye x = 3.",
            },
            {
                "lang": "hi",
                "instruction": "HTTP vs HTTPS?",
                "generated": "HTTPS में TLS encryption होती है।",
            },
            {
                "lang": "en",
                "instruction": "not in eval set",
                "generated": "ignored",
            },
        ]
        report = scorer.score_prompts("reasoner", generations, prompts)
        self.assertEqual(report["prompts_defined"], 2)
        self.assertEqual(report["prompts_matched"], 2)
        self.assertEqual(report["task_success"], 2)
        self.assertEqual(report["task_success_rate"], 1.0)
        self.assertEqual(report["script_ok"], 2)
        self.assertEqual(report["by_lang"]["hinglish"]["task_success"], 1)
        self.assertEqual(report["by_check_type"]["number"]["total"], 1)

    def test_score_directory_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            prompts = [
                {
                    "role": role,
                    "lang": "en",
                    "instruction": f"question for {role}",
                    "input": "",
                    "check": {"type": "contains", "all": ["answer"], "any": []},
                }
                for role in ("coder", "reasoner", "output")
            ]
            prompt_path = tmp_path / "eval_prompts.jsonl"
            prompt_path.write_text(
                "\n".join(json.dumps(p) for p in prompts) + "\n", encoding="utf-8"
            )
            for role in ("coder", "reasoner", "output"):
                (tmp_path / f"eval_{role}.json").write_text(
                    json.dumps(
                        {
                            "role": role,
                            "generations": [
                                {
                                    "lang": "en",
                                    "instruction": f"question for {role}",
                                    "generated": "Here is the answer.",
                                }
                            ],
                        }
                    ),
                    encoding="utf-8",
                )
            out_path = tmp_path / "score.json"
            code = scorer.main(
                [
                    "--dir",
                    str(tmp_path),
                    "--prompts",
                    str(prompt_path),
                    "--output",
                    str(out_path),
                ]
            )
            self.assertEqual(code, 0)
            report = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(len(report["summary"]), 3)
            self.assertTrue(all(r["task_success"] == 1 for r in report["summary"]))


if __name__ == "__main__":
    unittest.main()
