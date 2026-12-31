from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_builder():
    path = ROOT / "kaggle" / "build_notebooks.py"
    spec = importlib.util.spec_from_file_location("rex_tri_build_notebooks", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load build_notebooks.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


builder = _load_builder()


def _load_eval_builder():
    path = ROOT / "kaggle" / "build_eval_kernel.py"
    spec = importlib.util.spec_from_file_location("rex_tri_build_eval_kernel", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load build_eval_kernel.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


eval_builder = _load_eval_builder()
EXPECTED_KERNELS = {
    "rex-tri-coder-hi",
    "rex-tri-reasoner-hi",
    "rex-tri-output-hi",
    "rex-tri-merge-coder",
    "rex-tri-merge-reasoner",
    "rex-tri-merge-output",
}


class NotebookBuilderTests(unittest.TestCase):
    def _build(self, username="stage-account", hf_org="my-org"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        output_dir = Path(tmp.name) / "kernels"
        folders = builder.build_all(
            username=username,
            hf_org=hf_org,
            output_dir=output_dir,
            private=True,
        )
        return output_dir, folders

    def test_build_all_creates_six_valid_notebooks_and_metadata(self):
        output_dir, folders = self._build()
        self.assertEqual({folder.name for folder in folders}, EXPECTED_KERNELS)
        for folder in folders:
            metadata = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["id"], f"stage-account/{folder.name}")
            self.assertNotIn("atinl99", metadata["id"].lower())
            self.assertEqual(metadata["language"], "python")
            self.assertEqual(metadata["kernel_type"], "notebook")
            self.assertIs(metadata["enable_internet"], True)
            self.assertIs(metadata["is_private"], True)
            if folder.name.startswith("rex-tri-merge-"):
                self.assertIs(metadata["enable_gpu"], False)
                self.assertEqual(metadata["dataset_sources"], [])
            else:
                self.assertIs(metadata["enable_gpu"], True)
                self.assertEqual(
                    metadata["dataset_sources"], ["stage-account/rex-tri-datasets"]
                )
            notebook_path = folder / metadata["code_file"]
            self.assertTrue(notebook_path.is_file())
            notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
            self.assertEqual(notebook["nbformat"], 4)
            self.assertEqual(notebook["metadata"]["kernelspec"]["language"], "python")
            self.assertGreater(len(notebook["cells"]), 5)
            for cell in notebook["cells"]:
                self.assertIn(cell["cell_type"], {"code", "markdown"})
                self.assertTrue(cell["source"])
                if cell["cell_type"] == "code":
                    self.assertEqual(cell["outputs"], [])
        self.assertTrue(output_dir.is_dir())

    def test_training_notebooks_embed_script_config_and_push_step(self):
        _, folders = self._build()
        by_name = {folder.name: folder for folder in folders}
        for spec in builder.TRAIN_ROLES:
            role = spec["role"]
            folder = by_name[spec["kernel"]]
            notebook = json.loads((folder / spec["notebook"]).read_text(encoding="utf-8"))
            text = "\n".join("".join(cell["source"]) for cell in notebook["cells"])
            self.assertIn('ROLE = "%s"' % role, text)
            self.assertIn('MODEL_ID = "%s"' % spec["model_id"], text)
            self.assertIn(f"/kaggle/input/rex-tri-datasets/{spec['data_file']}", text)
            self.assertIn("%%writefile /kaggle/working/train_lora.py", text)
            self.assertIn("def main(argv", text)
            self.assertIn("PUSH_ADAPTER_TO", text)
            self.assertIn(f"my-org/{spec['adapter_suffix']}", text)
            self.assertIn("HF_TOKEN", text)
            self.assertIn("dataset source", text)
            self.assertIn("def ensure_dataset_file(name, preferred):", text)
            self.assertIn("_FALLBACK_DATASETS", text)
            self.assertIn("using embedded fallback", text)
            self.assertIn(f'"{spec["data_file"]}"', text)

    def test_dataset_helper_embeds_exact_local_seed_bytes(self):
        import base64
        import gzip

        for filename in ("coder_seed.jsonl", "smoke_prompts.jsonl"):
            source = builder.build_dataset_helper_cell([filename])
            compile(source, "<dataset_helper>", "exec")
            encoded = base64.b64encode(
                gzip.compress((ROOT / "datasets" / filename).read_bytes(), mtime=0)
            ).decode("ascii")
            self.assertIn(encoded, source)

    def test_merge_notebooks_contain_merge_step_and_optional_hub_push(self):
        _, folders = self._build(hf_org="my-org")
        by_name = {folder.name: folder for folder in folders}
        for spec in builder.TRAIN_ROLES:
            role = spec["role"]
            folder = by_name[f"rex-tri-merge-{role}"]
            notebook = json.loads(
                (folder / f"rex_tri_merge_{role}.ipynb").read_text(encoding="utf-8")
            )
            text = "\n".join("".join(cell["source"]) for cell in notebook["cells"])
            self.assertIn("%%writefile /kaggle/working/merge_adapter.py", text)
            self.assertIn("def main(argv", text)
            self.assertIn("PUSH_MERGED_TO_HUB", text)
            self.assertIn("CLEANUP_AFTER_UPLOAD", text)
            self.assertIn("shutil.rmtree", text)
            self.assertIn(spec["model_id"], text)
            self.assertIn(f"my-org/{spec['adapter_suffix']}", text)
            self.assertIn(f"my-org/{spec['merged_suffix']}", text)
            self.assertIn("MAX_SHARD_SIZE", text)
            self.assertIn('MAX_SHARD_SIZE = "1GB"', text)
            # Regression: json.dumps emits lowercase true/false, which crashes
            # the Python config cell with NameError (seen in merge-coder v1).
            self.assertNotIn(": true", text)
            self.assertNotIn(": false", text)
            config_source = next(
                "".join(cell["source"])
                for cell in notebook["cells"]
                if cell["cell_type"] == "code"
                and "JOB = " in "".join(cell["source"])
            )
            namespace: dict = {}
            exec(compile(config_source, "<merge_config>", "exec"), namespace)
            self.assertIsInstance(namespace["JOB"]["gguf"], bool)
            self.assertEqual(namespace["JOB"]["role"], role)
            self.assertIn("Q4_K_M", text)
            self.assertIn("/tmp/llama.cpp", text)
            self.assertIn("--clear-base-cache", text)
            if role in ("coder", "output"):
                self.assertIn("BUILD_LLAMA = True", text)
                self.assertIn("llama-quantize", text)
                self.assertIn("gguf-py", text)
                self.assertIn('shutil.which("cmake")', text)
            else:
                self.assertIn("BUILD_LLAMA = False", text)
            self.assertNotIn("atinl99", text.lower())

    def test_cli_warns_on_placeholder_and_supports_public(self):
        with tempfile.TemporaryDirectory() as tmp:
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = builder.main(["--output-dir", tmp, "--public"])
            self.assertEqual(code, 0)
            stdout = buffer.getvalue()
            self.assertIn("WARNING: using placeholder Kaggle username", stdout)
            self.assertIn("WARNING: using placeholder Hugging Face owner", stdout)
            for kernel in EXPECTED_KERNELS:
                metadata = json.loads(
                    (Path(tmp) / kernel / "kernel-metadata.json").read_text(encoding="utf-8")
                )
                self.assertEqual(metadata["id"], f"YOUR_KAGGLE_USERNAME/{kernel}")
                self.assertIs(metadata["is_private"], False)
                expected_sources = (
                    []
                    if kernel.startswith("rex-tri-merge-")
                    else ["YOUR_KAGGLE_USERNAME/rex-tri-datasets"]
                )
                self.assertEqual(metadata["dataset_sources"], expected_sources)

    def test_cli_rejects_invalid_username_org_and_existing_account(self):
        with tempfile.TemporaryDirectory() as tmp:
            for args in (
                ["--kaggle-username", "bad/name", "--output-dir", tmp],
                ["--hf-org", "bad/org", "--output-dir", tmp],
                ["--kaggle-username", "atinl99", "--output-dir", tmp],
            ):
                with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                    builder.main(args)

    def test_build_all_supports_qwen_output_and_local_only_outputs(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        output_dir = Path(tmp.name) / "kernels"
        folders = builder.build_all(
            username="atinl99",
            hf_org="Atinl99",
            output_dir=output_dir,
            private=True,
            push_to_hub=False,
            output_family="qwen-1.5b",
        )
        by_name = {folder.name: folder for folder in folders}
        output_nb = json.loads(
            (by_name["rex-tri-output-hi"] / "rex_tri_output_hi.ipynb").read_text(
                encoding="utf-8"
            )
        )
        output_text = "\n".join("".join(c["source"]) for c in output_nb["cells"])
        self.assertIn('MODEL_ID = "Qwen/Qwen2.5-1.5B-Instruct"', output_text)
        self.assertIn("PUSH_ADAPTER_TO = None", output_text)
        self.assertNotIn("llama-output-3b-hindi-adapter", output_text)
        merge_nb = json.loads(
            (by_name["rex-tri-merge-output"] / "rex_tri_merge_output.ipynb").read_text(
                encoding="utf-8"
            )
        )
        merge_text = "\n".join("".join(c["source"]) for c in merge_nb["cells"])
        self.assertIn("Atinl99/qwen-output-15b-hindi-adapter", merge_text)
        self.assertIn("Atinl99/qwen-output-15b-hindi", merge_text)
        self.assertIn("Qwen/Qwen2.5-1.5B-Instruct", merge_text)
        self.assertIn("PUSH_MERGED_TO_HUB = False", merge_text)
        coder_merge = json.loads(
            (by_name["rex-tri-merge-coder"] / "rex_tri_merge_coder.ipynb").read_text(
                encoding="utf-8"
            )
        )
        coder_text = "\n".join("".join(c["source"]) for c in coder_merge["cells"])
        self.assertIn("Atinl99/qwen-coder-3b-hindi", coder_text)

    def test_eval_kernel_builder_embeds_eval_script_and_adapters(self):
        with tempfile.TemporaryDirectory() as tmp:
            folders = eval_builder.build_all(
                username="stage-account",
                hf_org="my-org",
                output_dir=Path(tmp),
                private=True,
                output_family="qwen-1.5b",
            )
            self.assertEqual({f.name for f in folders}, {"rex-tri-eval"})
            folder = folders[0]
            metadata = json.loads(
                (folder / "kernel-metadata.json").read_text(encoding="utf-8")
            )
            self.assertEqual(metadata["id"], "stage-account/rex-tri-eval")
            self.assertIs(metadata["enable_gpu"], True)
            self.assertEqual(
                metadata["dataset_sources"], ["stage-account/rex-tri-datasets"]
            )
            notebook = json.loads(
                (folder / "rex_tri_eval.ipynb").read_text(encoding="utf-8")
            )
            text = "\n".join("".join(cell["source"]) for cell in notebook["cells"])
            self.assertIn("%%writefile /kaggle/working/evaluate_adapter.py", text)
            self.assertIn("%%writefile /kaggle/working/train_lora.py", text)
            self.assertIn("def summarize_generations", text)
            self.assertIn("my-org/qwen-coder-3b-hindi-adapter", text)
            self.assertIn("my-org/qwen25-vl-3b-hindi-adapter", text)
            self.assertIn("my-org/qwen-output-15b-hindi-adapter", text)
            self.assertIn("Qwen/Qwen2.5-1.5B-Instruct", text)
            self.assertIn("--extra-prompts", text)
            self.assertIn("eval_prompts.jsonl", text)
            self.assertIn('"--eval-ratio", "0"', text)
            self.assertIn("def ensure_dataset_file(name, preferred):", text)
            self.assertIn("data_file = ensure_dataset_file", text)
            self.assertIn("extra_prompts = ensure_dataset_file", text)
            self.assertIn("role_hf_home", text)
            self.assertIn("shutil.rmtree(role_hf_home", text)
            self.assertIn('"status": "error"', text)
            self.assertIn("FAILED {role}", text)
            self.assertNotIn("atinl99", text.lower())
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                eval_builder.main(["--kaggle-username", "atinl99", "--output-dir", tmp])

    def test_cli_allows_existing_account_only_with_explicit_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                code = builder.main([
                    "--kaggle-username", "atinl99",
                    "--hf-org", "Atinl99",
                    "--allow-existing-account",
                    "--output-dir", tmp,
                ])
            self.assertEqual(code, 0)
            metadata = json.loads(
                (Path(tmp) / "rex-tri-coder-hi" / "kernel-metadata.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(metadata["id"], "atinl99/rex-tri-coder-hi")
            self.assertEqual(
                metadata["dataset_sources"], ["atinl99/rex-tri-datasets"]
            )
            merge_text = (
                Path(tmp) / "rex-tri-merge-coder" / "rex_tri_merge_coder.ipynb"
            ).read_text(encoding="utf-8")
            self.assertIn("Atinl99/qwen-coder-3b-hindi-adapter", merge_text)
            merge_output_meta = json.loads(
                (
                    Path(tmp) / "rex-tri-merge-output" / "kernel-metadata.json"
                ).read_text(encoding="utf-8")
            )
            self.assertEqual(merge_output_meta["id"], "atinl99/rex-tri-merge-output")


if __name__ == "__main__":
    unittest.main()
