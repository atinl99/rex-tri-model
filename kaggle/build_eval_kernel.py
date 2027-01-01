"""Generate a Kaggle GPU kernel that runs smoke-test generation on trained adapters.

The generated kernel attaches the `rex-tri-datasets` Kaggle dataset, loads each
role's public LoRA adapter from the Hugging Face Hub, and calls
`training/evaluate_adapter.py` to write raw generations + descriptive summary
JSON files. No Hugging Face token is needed inside Kaggle because the adapters
are public.

Run from the deliverable root (deliverables/rex_tri_model):
    python kaggle/build_eval_kernel.py --kaggle-username <account> \
        --hf-org <hf-owner> --output-dir kaggle/eval_kernel
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_notebooks as bn  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EVAL_SCRIPT = ROOT / "training" / "evaluate_adapter.py"


def build_eval_notebook(
    hf_org: str,
    *,
    output_family: str = "llama",
    dataset_slug: str = "rex-tri-datasets",
    data_version: str = "v2",
    prompts_file: str | None = None,
    adapters: dict[str, str] | None = None,
) -> list[dict]:
    roles = bn.resolved_train_roles(output_family)
    if prompts_file is None:
        prompts_file = bn.eval_prompts_file_for(data_version)
    data_files = {
        spec["role"]: bn.data_file_for(spec["role"], data_version) for spec in roles
    }
    jobs = [
        {
            "role": spec["role"],
            "base_model": spec["model_id"],
            "adapter": (
                adapters.get(spec["role"], f"{hf_org}/{spec['adapter_suffix']}")
                if adapters
                else f"{hf_org}/{spec['adapter_suffix']}"
            ),
        }
        for spec in roles
    ]
    config_cell = (
        f'DATASET_DIR = "/kaggle/input/{dataset_slug}"\n'
        "MAX_NEW_TOKENS = 256\n"
        f"PROMPTS_FILE = {json.dumps(prompts_file)}\n"
        f"DATA_FILES = {json.dumps(data_files, indent=4)}\n"
        f"ROLES = {json.dumps(jobs, indent=4)}\n"
    )
    run_cell = '''import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

extra_prompts = ensure_dataset_file(
    PROMPTS_FILE, f"{DATASET_DIR}/{PROMPTS_FILE}"
)
results = []
for job in ROLES:
    role = job["role"]
    out_file = f"/kaggle/working/eval_{role}.json"
    data_name = DATA_FILES[role]
    data_file = ensure_dataset_file(data_name, f"{DATASET_DIR}/{data_name}")
    cmd = [
        sys.executable, "/kaggle/working/evaluate_adapter.py",
        "--role", role,
        "--base-model", job["base_model"],
        "--adapter", job["adapter"],
        "--data", data_file,
        "--extra-prompts", extra_prompts,
        "--eval-ratio", "0",
        "--output", out_file,
        "--max-new-tokens", str(MAX_NEW_TOKENS),
    ]
    # Isolate each role's HF cache in /tmp and delete it afterwards so three
    # base checkpoints are never accumulated on disk at the same time.
    role_hf_home = f"/tmp/hf_eval_{role}"
    env = dict(os.environ)
    env["HF_HOME"] = role_hf_home
    print("Running:", " ".join(cmd))
    try:
        subprocess.run(cmd, check=True, env=env)
        result = json.loads(Path(out_file).read_text(encoding="utf-8"))
        results.append({"role": role, "status": "ok", **result["summary"]})
    except Exception as exc:
        results.append({"role": role, "status": "error", "error": f"{type(exc).__name__}: {exc}"})
        print(f"FAILED {role}: {type(exc).__name__}: {exc}")
    finally:
        shutil.rmtree(role_hf_home, ignore_errors=True)

print(json.dumps(results, ensure_ascii=False, indent=2))
Path("/kaggle/working/summary.json").write_text(
    json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
)
'''
    prompt_label = "eval_prompts_v3.jsonl (90 legacy + 18 safety prompts)" if data_version == "v3" else "eval_prompts.jsonl (30 prompts per role)"
    return [
        bn.cell(
            "markdown",
            "# REX Tri-Model · Frozen eval generation\n\n"
            "Runs `training/evaluate_adapter.py` for Coder, Reasoner+Vision and "
            f"Output on the frozen `{prompt_label}` benchmark (10 legacy prompts per "
            "role per language; `--eval-ratio 0` skips extra holdout rows). It "
            "writes raw generations and descriptive statistics (`eval_<role>.json`, "
            "`summary.json`); score them locally with `training/score_eval.py` "
            "against the `check` fields in the prompts file.\n\n"
            "**Before running:** publish the three adapters to the Hugging Face Hub "
            "and enable GPU T4 + Internet. The prompts are synthetic and "
            "machine-checkable, not a native-speaker quality benchmark.",
        ),
        bn.cell("code", bn.PIP_INSTALL),
        bn.cell(
            "code",
            "import torch\n"
            "assert torch.cuda.is_available(), "
            "'Enable a GPU accelerator in Kaggle settings before running.'\n"
            "print(torch.cuda.get_device_name(0))\n",
        ),
        bn.cell(
            "code",
            "%%writefile /kaggle/working/train_lora.py\n"
            + bn.TRAIN_SCRIPT.read_text(encoding="utf-8"),
        ),
        bn.cell(
            "code",
            "%%writefile /kaggle/working/evaluate_adapter.py\n"
            + EVAL_SCRIPT.read_text(encoding="utf-8"),
        ),
        bn.cell(
            "code",
            bn.build_dataset_helper_cell(
                [prompts_file] + [data_files[job["role"]] for job in jobs]
            ),
        ),
        bn.cell("code", config_cell),
        bn.cell("code", run_cell),
        bn.cell(
            "markdown",
            "## Outputs\n\n"
            "`eval_coder.json`, `eval_reasoner.json`, `eval_output.json` and "
            "`summary.json` contain the generated text and descriptive counts "
            "(including how often Hinglish outputs contained Devanagari, which the "
            "prompt directive forbids). After downloading them, run "
            f"`python training/score_eval.py --dir <downloaded_dir> --prompts "
            f"datasets/{prompts_file} --output score_summary.json` for the "
            "automatic check results; still review the raw text manually.\n",
        ),
    ]


def build_all(
    *,
    username: str,
    hf_org: str,
    output_dir: Path,
    private: bool = True,
    output_family: str = "llama",
    dataset_slug: str = "rex-tri-datasets",
    data_version: str = "v2",
    prompts_file: str | None = None,
    adapters: dict[str, str] | None = None,
) -> list[Path]:
    if data_version not in bn.DATA_VERSIONS:
        raise ValueError(f"Unsupported data version '{data_version}'")
    folder = output_dir / "rex-tri-eval"
    folder.mkdir(parents=True, exist_ok=True)
    notebook = "rex_tri_eval.ipynb"
    cells = build_eval_notebook(
        hf_org,
        output_family=output_family,
        dataset_slug=dataset_slug,
        data_version=data_version,
        prompts_file=prompts_file,
        adapters=adapters,
    )
    bn.write_notebook(folder, notebook, cells)
    bn.write_metadata(
        folder,
        kernel_id=f"{username}/rex-tri-eval",
        title="REX Tri Eval",
        code_file=notebook,
        enable_gpu=True,
        private=private,
        dataset_sources=[f"{username}/{dataset_slug}"],
    )
    return [folder]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kaggle-username", default="YOUR_KAGGLE_USERNAME")
    parser.add_argument("--hf-org", default="YOUR_HF_ORG")
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "kaggle" / "eval_kernel"),
        help="Directory where the eval kernel folder is written",
    )
    parser.add_argument("--dataset-slug", default="rex-tri-datasets")
    parser.add_argument("--public", action="store_true")
    parser.add_argument(
        "--allow-existing-account",
        action="store_true",
        help="Explicitly authorise the existing atinl99 Kaggle account",
    )
    parser.add_argument(
        "--output-family",
        choices=sorted(bn.OUTPUT_FAMILIES),
        default="llama",
    )
    parser.add_argument(
        "--data-version",
        choices=list(bn.DATA_VERSIONS),
        default="v2",
        help="Dataset version for prompts/training rows (default v2; v3 uses eval_prompts_v3.jsonl)",
    )
    parser.add_argument(
        "--prompts-file",
        default=None,
        help="Override the prompts filename inside the attached dataset",
    )
    args = parser.parse_args(argv)
    if not args.kaggle_username or "/" in args.kaggle_username:
        parser.error("--kaggle-username must be a plain Kaggle username")
    if args.kaggle_username.lower() == "atinl99" and not args.allow_existing_account:
        parser.error(
            "atinl99 is the existing first account. Pass the second Kaggle "
            "account or add --allow-existing-account if explicitly authorised."
        )
    if not args.hf_org or "/" in args.hf_org:
        parser.error("--hf-org must be a plain user/org name")
    if not args.dataset_slug or "/" in args.dataset_slug:
        parser.error("--dataset-slug must be a plain Kaggle dataset slug")
    for folder in build_all(
        username=args.kaggle_username,
        hf_org=args.hf_org,
        output_dir=Path(args.output_dir),
        private=not args.public,
        output_family=args.output_family,
        dataset_slug=args.dataset_slug,
        data_version=args.data_version,
        prompts_file=args.prompts_file,
    ):
        print("Built", folder)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
