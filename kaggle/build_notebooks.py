"""Generate Kaggle-ready notebooks and kernel metadata for the REX tri-model build.

Run from the deliverable root (deliverables/rex_tri_model):

    python kaggle/build_notebooks.py --kaggle-username <second_kaggle_account> \
        --hf-org <hf-owner> --output-dir kaggle/kernels

The generated folders can be pushed with the Kaggle CLI, one at a time:

    kaggle kernels push -p kaggle/kernels/rex-tri-coder-hi --accelerator NvidiaTeslaT4
    kaggle kernels push -p kaggle/kernels/rex-tri-reasoner-hi --accelerator NvidiaTeslaT4
    kaggle kernels push -p kaggle/kernels/rex-tri-output-hi --accelerator NvidiaTeslaT4
    kaggle kernels push -p kaggle/kernels/rex-tri-merge-coder
    kaggle kernels push -p kaggle/kernels/rex-tri-merge-reasoner
    kaggle kernels push -p kaggle/kernels/rex-tri-merge-output

Kaggle allows one account per person. Use an account you are authorised to use
and keep GPU quota in mind; nothing here bypasses Kaggle limits.
"""
from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRAIN_SCRIPT = ROOT / "training" / "train_lora.py"
MERGE_SCRIPT = ROOT / "training" / "merge_adapter.py"

TRAIN_ROLES = [
    {
        "role": "coder",
        "kernel": "rex-tri-coder-hi",
        "notebook": "rex_tri_coder_hi.ipynb",
        "title": "REX Tri Coder Hi",
        "model_id": "Qwen/Qwen2.5-Coder-3B-Instruct",
        "adapter_suffix": "qwen-coder-3b-hindi-adapter",
        "merged_suffix": "qwen-coder-3b-hindi",
        "data_file": "coder_synth.jsonl",
        "arch_note": (
            "Qwen2.5-Coder-3B-Instruct is ungated and strong at code generation, "
            "but it is released under the Qwen Research License (not Apache-2.0). "
            "Review that licence before any public/commercial use; "
            "Qwen2.5-Coder-7B-Instruct and 1.5B-Instruct are Apache-2.0 options. "
            "LoRA adapts the model to Hindi/Hinglish instructions and explanations."
        ),
    },
    {
        "role": "reasoner",
        "kernel": "rex-tri-reasoner-hi",
        "notebook": "rex_tri_reasoner_hi.ipynb",
        "title": "REX Tri Reasoner Hi",
        "model_id": "Qwen/Qwen2.5-VL-3B-Instruct",
        "adapter_suffix": "qwen25-vl-3b-hindi-adapter",
        "merged_suffix": "qwen25-vl-3b-hindi",
        "data_file": "reasoner_synth.jsonl",
        "arch_note": (
            "Qwen2.5-VL-3B-Instruct handles images and text; it is released under "
            "the Qwen Research License (Qwen2.5-VL-7B-Instruct is Apache-2.0, and "
            "Phi-3.5-vision-instruct is MIT but older and weaker at Hindi). v1 LoRA "
            "trains on text rows only; the vision tower remains from the base "
            "checkpoint, so validate image and Hindi OCR/vision tasks separately."
        ),
    },
    {
        "role": "output",
        "kernel": "rex-tri-output-hi",
        "notebook": "rex_tri_output_hi.ipynb",
        "title": "REX Tri Output Hi",
        "model_id": "meta-llama/Llama-3.2-3B-Instruct",
        "adapter_suffix": "llama-output-3b-hindi-adapter",
        "merged_suffix": "llama-output-3b-hindi",
        "data_file": "output_synth.jsonl",
        "arch_note": (
            "meta-llama/Llama-3.2-3B-Instruct is gated under the Llama 3.2 Community "
            "Licence: accept it on Hugging Face and use an HF token that can access "
            "it. If you need an ungated fallback, run the builder with "
            "--output-family qwen-1.5b to use Qwen/Qwen2.5-1.5B-Instruct "
            "(Apache-2.0) and its separate adapter/merged repo names."
        ),
    },
]

OUTPUT_FAMILIES = {
    "llama": {
        "model_id": "meta-llama/Llama-3.2-3B-Instruct",
        "title": "REX Tri Output Hi",
        "adapter_suffix": "llama-output-3b-hindi-adapter",
        "merged_suffix": "llama-output-3b-hindi",
        "arch_note": (
            "meta-llama/Llama-3.2-3B-Instruct is gated under the Llama 3.2 Community "
            "Licence: accept it on Hugging Face and use an HF token that can access "
            "it. If you need an ungated fallback, run the builder with "
            "--output-family qwen-1.5b to use Qwen/Qwen2.5-1.5B-Instruct "
            "(Apache-2.0) and its separate adapter/merged repo names."
        ),
    },
    "qwen-1.5b": {
        "model_id": "Qwen/Qwen2.5-1.5B-Instruct",
        "title": "REX Tri Output Hi",
        "adapter_suffix": "qwen-output-15b-hindi-adapter",
        "merged_suffix": "qwen-output-15b-hindi",
        "arch_note": (
            "Qwen/Qwen2.5-1.5B-Instruct is ungated and Apache-2.0 licensed. It is "
            "the permissive Output/Orchestrator fallback when the gated Llama 3.2 "
            "base or a Kaggle HF_TOKEN secret is unavailable; it is smaller, so "
            "validate synthesis quality before production use."
        ),
    },
}


def resolved_train_roles(output_family: str = "llama") -> list[dict]:
    """Return TRAIN_ROLES with the selected Output base family applied."""
    family = OUTPUT_FAMILIES[output_family]
    roles = []
    for spec in TRAIN_ROLES:
        item = dict(spec)
        if item["role"] == "output":
            item.update(
                model_id=family["model_id"],
                title=family["title"],
                adapter_suffix=family["adapter_suffix"],
                merged_suffix=family["merged_suffix"],
                arch_note=family["arch_note"],
            )
        roles.append(item)
    return roles


DATA_VERSIONS = ("v2", "v3")


def data_file_for(role: str, data_version: str = "v2") -> str:
    """Return the corpus filename for the requested data version."""
    if data_version == "v2":
        return f"{role}_synth.jsonl"
    if data_version == "v3":
        return f"{role}_synth_v3.jsonl"
    raise ValueError(f"Unsupported data version '{data_version}'")


def eval_prompts_file_for(data_version: str = "v2") -> str:
    if data_version == "v2":
        return "eval_prompts.jsonl"
    if data_version == "v3":
        return "eval_prompts_v3.jsonl"
    raise ValueError(f"Unsupported data version '{data_version}'")

PIP_INSTALL = (
    '%pip install -q "transformers==4.51.3" "peft==0.15.2" "datasets==3.5.0" '
    '"accelerate==1.6.0" "bitsandbytes>=0.45.0" "sentencepiece" "protobuf" '
    '"huggingface_hub<1.0"\n'
)

SECRETS_CELL = '''import os

try:
    from kaggle_secrets import UserSecretsClient
    token = UserSecretsClient().get_secret("HF_TOKEN")
except Exception:
    token = os.environ.get("HF_TOKEN")

if token:
    os.environ["HF_TOKEN"] = token
    print("HF_TOKEN loaded (value hidden).")
else:
    print("WARNING: HF_TOKEN not found. Gated models and Hub uploads will not work.")
'''


def cell(kind: str, source: str) -> dict:
    result = {
        "cell_type": kind,
        "metadata": {},
        "source": source.splitlines(keepends=True),
    }
    if kind == "code":
        result.update(execution_count=None, outputs=[])
    return result


def write_notebook(folder: Path, filename: str, cells: list[dict]) -> None:
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 4,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python"},
        },
        "cells": cells,
    }
    (folder / filename).write_text(
        json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8"
    )


def write_metadata(
    folder: Path,
    *,
    kernel_id: str,
    title: str,
    code_file: str,
    enable_gpu: bool,
    private: bool,
    dataset_sources: list[str] | None = None,
) -> None:
    metadata = {
        "id": kernel_id,
        "title": title,
        "code_file": code_file,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": private,
        "enable_gpu": enable_gpu,
        "enable_tpu": False,
        "enable_internet": True,
        "dataset_sources": list(dataset_sources or []),
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }
    (folder / "kernel-metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )


def build_dataset_helper_cell(files: list[str]) -> str:
    """Return a cell that resolves mounted data files with an embedded fallback.

    Kaggle occasionally starts a queued kernel without its attached dataset
    mounted (or mounts it under an unexpected folder). The helper first checks
    the expected path, then searches ``/kaggle/input`` by filename, and only
    as a last resort writes the exact files embedded at build time to a temp
    folder. Payloads are gzip-compressed + base64-encoded so the v2 synthetic
    corpora stay small in the notebook JSON. For reviewed datasets, mount or
    attach your own file and edit the path/config instead.
    """
    import gzip

    payload = {
        name: base64.b64encode(
            gzip.compress((ROOT / "datasets" / name).read_bytes(), mtime=0)
        ).decode("ascii")
        for name in files
    }
    return f'''import base64
import gzip
import tempfile
from pathlib import Path

_FALLBACK_DATASETS = {payload!r}


def ensure_dataset_file(name, preferred):
    """Resolve a dataset file; fall back to an embedded copy only if not mounted."""
    preferred_path = Path(preferred)
    if preferred_path.is_file():
        return str(preferred_path)
    input_root = Path("/kaggle/input")
    if input_root.is_dir():
        matches = sorted(input_root.rglob(name))
        if matches:
            print("Dataset file not at expected path; using", matches[0])
            return str(matches[0])
        print(
            "/kaggle/input top-level entries:",
            sorted(path.name for path in input_root.iterdir()),
        )
    fallback_dir = Path(tempfile.gettempdir()) / "rex_fallback_data"
    fallback_dir.mkdir(parents=True, exist_ok=True)
    target = fallback_dir / name
    target.write_bytes(gzip.decompress(base64.b64decode(_FALLBACK_DATASETS[name])))
    print(
        "WARNING:", name,
        "was not found under /kaggle/input; using embedded fallback at",
        target,
    )
    return str(target)
'''


def build_training_notebook(
    spec: dict,
    hf_org: str,
    *,
    push_to_hub: bool = True,
    data_version: str = "v2",
    steps: int = 140,
) -> list[dict]:
    role = spec["role"]
    adapter_repo = f"{hf_org}/{spec['adapter_suffix']}"
    adapter_repo_literal = f'"{adapter_repo}"' if push_to_hub else "None"
    dataset_slug = "rex-tri-datasets"
    data_file = data_file_for(role, data_version)
    corpus_label = "v3 (Level 3) synthetic corpus" if data_version == "v3" else "v2 synthetic corpus"
    hub_step = (
        "2. Add a Kaggle secret `HF_TOKEN` (Hugging Face token with write access).\n"
        if push_to_hub
        else "2. No `HF_TOKEN` secret is needed for this build: the adapter stays in "
        "`/kaggle/working/`; download it and upload locally.\n"
    )
    markdown_intro = (
        f"# REX Tri-Model · {role.capitalize()} fine-tuning (Hindi + Hinglish)\n\n"
        f"{spec['arch_note']}\n\n"
        "**Steps before running**\n"
        "1. Upload `datasets/*.jsonl` as a private Kaggle Dataset named "
        f"`{dataset_slug}` under this same Kaggle account **before pushing** this "
        "kernel. The generated metadata attaches it as a dataset source, so it "
        "mounts at `/kaggle/input/rex-tri-datasets/` (or edit `DATA` to point at "
        "another attached reviewed dataset). If the mount is missing at runtime, "
        "the dataset helper falls back to the embedded copy of the JSONL file.\n"
        + hub_step
        + "3. Enable **GPU** and **Internet** in notebook settings.\n"
        f"4. The {corpus_label} is machine-verified synthetic templates and is "
        "still NOT native-speaker reviewed. Replace it with a reviewed dataset "
        "(5,000-15,000 rows) before judging model quality.\n"
    )
    config_cell = f'''ROLE = "{role}"
MODEL_ID = "{spec["model_id"]}"
# Mount datasets/{data_file} as a Kaggle Dataset named rex-tri-datasets,
# or point DATA at your own reviewed JSONL file. If the mount is missing, this
# resolves the file under /kaggle/input or falls back to the embedded copy.
DATA = ensure_dataset_file(
    "{data_file}",
    "/kaggle/input/{dataset_slug}/{data_file}",
)
OUTPUT = "/kaggle/working/rex-{role}-hi"
# {steps} steps x 8 grad-accum = {steps * 8:,} samples.
# Raise toward 300-800 steps once a larger reviewed dataset is mounted.
STEPS = {steps}
MAX_LENGTH = 1024
BATCH_SIZE = 1
GRAD_ACCUM = 8
LEARNING_RATE = 2e-4
PUSH_ADAPTER_TO = {adapter_repo_literal}  # None keeps the adapter in Kaggle output only
'''
    run_cell = '''import subprocess
import sys

cmd = [
    sys.executable, "/kaggle/working/train_lora.py",
    "--role", ROLE,
    "--model-id", MODEL_ID,
    "--data", DATA,
    "--output", OUTPUT,
    "--steps", str(STEPS),
    "--max-length", str(MAX_LENGTH),
    "--batch-size", str(BATCH_SIZE),
    "--grad-accum", str(GRAD_ACCUM),
    "--lr", str(LEARNING_RATE),
]
print("Running:", " ".join(cmd))
subprocess.run(cmd, check=True)
'''
    metrics_cell = '''from pathlib import Path
print((Path(OUTPUT) / "metrics.json").read_text(encoding="utf-8"))
'''
    push_cell = '''from pathlib import Path

if PUSH_ADAPTER_TO:
    from huggingface_hub import HfApi

    token = os.environ.get("HF_TOKEN")
    if not token:
        raise RuntimeError("HF_TOKEN is required to push the adapter to the Hub.")
    api = HfApi(token=token)
    api.create_repo(PUSH_ADAPTER_TO, repo_type="model", exist_ok=True)
    api.upload_folder(
        folder_path=str(Path(OUTPUT) / "adapter"),
        repo_id=PUSH_ADAPTER_TO,
        repo_type="model",
        commit_message=f"Upload REX {ROLE} adapter (Hindi/Hinglish)",
    )
    print("Uploaded adapter to", PUSH_ADAPTER_TO)
else:
    print("PUSH_ADAPTER_TO is None; adapter stays in", Path(OUTPUT) / "adapter")
'''
    cells = [
        cell("markdown", markdown_intro),
        cell("code", PIP_INSTALL),
        cell(
            "code",
            "import torch\n"
            "assert torch.cuda.is_available(), "
            "'Enable a GPU accelerator in Kaggle settings before running.'\n"
            "print(torch.cuda.get_device_name(0))\n",
        ),
        cell("code", SECRETS_CELL),
        cell(
            "code",
            "%%writefile /kaggle/working/train_lora.py\n"
            + TRAIN_SCRIPT.read_text(encoding="utf-8"),
        ),
        cell("code", build_dataset_helper_cell([data_file])),
        cell("code", config_cell),
        cell("code", run_cell),
        cell("code", metrics_cell),
        cell("code", push_cell),
        cell(
            "markdown",
            "## Outputs\n\n"
            "`adapter/` holds the PEFT LoRA adapter and tokenizer/processor files; "
            "`metrics.json` and `run_config.json` record the measured run. Save a "
            "notebook version to keep `/kaggle/working` outputs, or rely on the Hub "
            "upload.\n\n"
            "Next: run `rex-tri-merge-export` to merge the adapter into the base "
            "model, export GGUF (causal roles) and publish merged weights.\n",
        ),
    ]
    return cells


def build_all(
    *,
    username: str,
    hf_org: str,
    output_dir: Path,
    private: bool = True,
    push_to_hub: bool = True,
    output_family: str = "llama",
    data_version: str = "v2",
    steps: int = 140,
) -> list[Path]:
    if data_version not in DATA_VERSIONS:
        raise ValueError(f"Unsupported data version '{data_version}'")
    written: list[Path] = []
    output_dir.mkdir(parents=True, exist_ok=True)
    roles = resolved_train_roles(output_family)

    for spec in roles:
        folder = output_dir / spec["kernel"]
        folder.mkdir(parents=True, exist_ok=True)
        cells = build_training_notebook(
            spec,
            hf_org,
            push_to_hub=push_to_hub,
            data_version=data_version,
            steps=steps,
        )
        write_notebook(folder, spec["notebook"], cells)
        write_metadata(
            folder,
            kernel_id=f"{username}/{spec['kernel']}",
            title=spec["title"],
            code_file=spec["notebook"],
            enable_gpu=True,
            private=private,
            dataset_sources=[f"{username}/rex-tri-datasets"],
        )
        written.append(folder)

    # One merge kernel per role so each kernel's /kaggle/working output stays
    # well below Kaggle's output size/file-count limits.
    for spec in roles:
        merge_kernel = f"rex-tri-merge-{spec['role']}"
        merge_folder = output_dir / merge_kernel
        merge_folder.mkdir(parents=True, exist_ok=True)
        merge_notebook = f"rex_tri_merge_{spec['role']}.ipynb"
        merge_cells = build_merge_notebook(spec, hf_org, push_to_hub=push_to_hub)
        write_notebook(merge_folder, merge_notebook, merge_cells)
        write_metadata(
            merge_folder,
            kernel_id=f"{username}/{merge_kernel}",
            title=f"REX Tri Merge {spec['role'].capitalize()}",
            code_file=merge_notebook,
            enable_gpu=False,
            private=private,
        )
        written.append(merge_folder)
    return written


def build_merge_notebook(
    spec: dict, hf_org: str, *, push_to_hub: bool = True
) -> list[dict]:
    """Return cells for a single-role merge/GGUF-export Kaggle kernel."""
    role = spec["role"]
    job = {
        "role": role,
        "base_model": spec["model_id"],
        "adapter": f"{hf_org}/{spec['adapter_suffix']}",
        "merged_repo": f"{hf_org}/{spec['merged_suffix']}",
        "gguf": role in ("coder", "output"),
    }
    merge_config = (
        f'HF_ORG = "{hf_org}"\n'
        'WORKDIR = "/kaggle/working/merged"\n'
        f"JOB = {job!r}\n"
        'LLAMA_REPO = "/tmp/llama.cpp"  # scratch build, not saved as kernel output\n'
        f"BUILD_LLAMA = {job['gguf']}   # clone + build llama-quantize for GGUF export\n"
        'QUANT = "Q4_K_M"\n'
        f"PUSH_MERGED_TO_HUB = {bool(push_to_hub)}   # set False to keep merged weights in kernel output\n"
        "CLEANUP_AFTER_UPLOAD = True   # free /kaggle/working disk after each Hub upload\n"
        "MAX_SHARD_SIZE = \"1GB\"       # keeps each merged safetensors file small for relay upload\n"
    )
    build_llama_cell = '''import os
import subprocess
import sys

if BUILD_LLAMA:
    if not os.path.isdir(LLAMA_REPO):
        subprocess.run(
            ["git", "clone", "--depth", "1",
             "https://github.com/ggml-org/llama.cpp.git", LLAMA_REPO],
            check=True,
        )
    import shutil

    if shutil.which("cmake") is None:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "cmake"],
            check=True,
        )
    subprocess.run(
        ["cmake", "-S", LLAMA_REPO, "-B", f"{LLAMA_REPO}/build",
         "-DGGML_NATIVE=OFF", "-DLLAMA_CURL=OFF"],
        check=True,
    )
    # Use the gguf-py bundled with this llama.cpp checkout so converter and
    # quantizer expect the same metadata schema.
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "-e",
         f"{LLAMA_REPO}/gguf-py"],
        check=True,
    )
    built = False
    for target in ("llama-quantize", "quantize"):
        result = subprocess.run(
            ["cmake", "--build", f"{LLAMA_REPO}/build", "--target", target, "-j", "2"]
        )
        if result.returncode == 0:
            built = True
            break
    if not built:
        subprocess.run(
            ["cmake", "--build", f"{LLAMA_REPO}/build", "-j", "2"], check=True
        )
    print("llama.cpp build ready at", LLAMA_REPO)
else:
    print("Skipping llama.cpp build.")
'''
    merge_run_cell = '''import os
import shutil
import subprocess
import sys

os.makedirs(WORKDIR, exist_ok=True)
quant_bin = None
if JOB["gguf"]:
    candidates = [
        f"{LLAMA_REPO}/build/bin/llama-quantize",
        f"{LLAMA_REPO}/build/bin/quantize",
        f"{LLAMA_REPO}/llama-quantize",
    ]
    quant_bin = next((path for path in candidates if os.path.isfile(path)), None)
    if quant_bin is None:
        raise RuntimeError("llama-quantize binary not found after build: " + str(candidates))
    print("Using quantizer:", quant_bin)

out_dir = f"{WORKDIR}/{JOB['role']}-merged"
cmd = [
    sys.executable, "/kaggle/working/merge_adapter.py",
    "--role", JOB["role"],
    "--base-model", JOB["base_model"],
    "--adapter", JOB["adapter"],
    "--output", out_dir,
    "--quant", QUANT,
    "--max-shard-size", MAX_SHARD_SIZE,
    "--clear-base-cache",
]
if PUSH_MERGED_TO_HUB:
    cmd += ["--push-to-hub", JOB["merged_repo"]]
if JOB["gguf"]:
    cmd += ["--llama-repo", LLAMA_REPO, "--quantize-bin", quant_bin]
print("Running:", " ".join(cmd))
subprocess.run(cmd, check=True)
if PUSH_MERGED_TO_HUB and CLEANUP_AFTER_UPLOAD:
    shutil.rmtree(out_dir, ignore_errors=True)
    print("Removed local copy after Hub upload:", out_dir)
'''
    gguf_note = (
        "converts it to f16 GGUF then quantizes to `Q4_K_M` (the intermediate f16 "
        "GGUF is deleted by default)"
        if job["gguf"]
        else "does not export GGUF for the vision Reasoner in v1"
    )
    return [
        cell(
            "markdown",
            f"# REX Tri-Model · Merge {role} adapter and export artifacts\n\n"
            f"This notebook downloads the `{job['adapter']}` adapter from the Hugging "
            f"Face Hub, merges it into `{job['base_model']}`, {gguf_note}, and "
            f"optionally pushes the result to `{job['merged_repo']}`.\n\n"
            "**Before running:** finish the training notebook, upload the adapter to "
            "the Hugging Face Hub (or edit `JOB` to point at a local dataset path), "
            "add the `HF_TOKEN` secret if `PUSH_MERGED_TO_HUB` is True, and enable "
            "Internet. Public adapters need no token inside Kaggle; set "
            "`PUSH_MERGED_TO_HUB = False` to keep the merged files in this kernel's "
            "output instead of uploading them from inside Kaggle.\n\n"
            "For the vision reasoner, v1 produces merged HF weights only. Serve it "
            "with a vision-capable runtime (vLLM or Transformers) rather than GGUF.",
        ),
        cell(
            "code",
            '%pip install -q "transformers==4.51.3" "peft==0.15.2" '
            '"accelerate==1.6.0" "bitsandbytes>=0.45.0" "sentencepiece" '
            '"protobuf" "huggingface_hub<1.0"\n',
        ),
        cell("code", SECRETS_CELL),
        cell(
            "code",
            "%%writefile /kaggle/working/merge_adapter.py\n"
            + MERGE_SCRIPT.read_text(encoding="utf-8"),
        ),
        cell("code", merge_config),
        cell("code", build_llama_cell),
        cell("code", merge_run_cell),
        cell(
            "markdown",
            "## Outputs\n\n"
            f"`/kaggle/working/merged/{role}-merged/` contains the merged Hugging Face "
            "checkpoint sharded at `MAX_SHARD_SIZE`"
            + (" and `model-q4_k_m.gguf`" if job["gguf"] else "")
            + ". The intermediate `model-f16.gguf` is deleted after quantization "
            "to save space. When `PUSH_MERGED_TO_HUB` and `CLEANUP_AFTER_UPLOAD` are "
            "True, the local copy is removed after a successful Hub upload to stay "
            "within Kaggle disk limits. Set `CLEANUP_AFTER_UPLOAD = False` to retain "
            "artifacts in `/kaggle/working/merged/`.\n",
        ),
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--kaggle-username",
        default="YOUR_KAGGLE_USERNAME",
        help="Second Kaggle account that will host the kernels (not atinl99)",
    )
    parser.add_argument(
        "--hf-org",
        default="YOUR_HF_ORG",
        help="Hugging Face org/user that will own the adapters and merged models",
    )
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "kaggle" / "kernels"),
        help="Directory where kernel folders are written",
    )
    parser.add_argument(
        "--public",
        action="store_true",
        help="Create public kernels (default private)",
    )
    parser.add_argument(
        "--allow-existing-account",
        action="store_true",
        help="Explicitly authorise generating kernels for the existing atinl99 "
        "Kaggle account (off by default; the original rule forbids using it)",
    )
    parser.add_argument(
        "--output-family",
        choices=sorted(OUTPUT_FAMILIES),
        default="llama",
        help="Output base family: llama (default, gated) or qwen-1.5b "
        "(ungated, Apache-2.0)",
    )
    parser.add_argument(
        "--skip-hub-push",
        action="store_true",
        help="Generate notebooks that keep adapters/merged models in Kaggle "
        "output only (no HF_TOKEN needed inside Kaggle)",
    )
    parser.add_argument(
        "--data-version",
        choices=list(DATA_VERSIONS),
        default="v2",
        help="Training corpus version: v2 (default) or v3 (Level 3 corpus)",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=140,
        help="Training steps (default 140; v3 experiments typically use 180)",
    )
    args = parser.parse_args(argv)
    if args.steps < 1:
        parser.error("--steps must be positive")
    if not args.kaggle_username or "/" in args.kaggle_username:
        parser.error("--kaggle-username must be a plain Kaggle username")
    if args.kaggle_username.lower() == "atinl99" and not args.allow_existing_account:
        parser.error(
            "atinl99 is the existing first account. Pass the second Kaggle "
            "account to --kaggle-username, or add --allow-existing-account if "
            "the account owner has explicitly authorised using atinl99."
        )
    if not args.hf_org or "/" in args.hf_org:
        parser.error("--hf-org must be a plain user/org name")
    if args.kaggle_username == "YOUR_KAGGLE_USERNAME":
        print(
            "WARNING: using placeholder Kaggle username. Re-run with "
            "--kaggle-username <your_second_kaggle_account> before pushing."
        )
    if args.hf_org == "YOUR_HF_ORG":
        print(
            "WARNING: using placeholder Hugging Face owner. Re-run with "
            "--hf-org <your_hf_user_or_org> before pushing."
        )
    folders = build_all(
        username=args.kaggle_username,
        hf_org=args.hf_org,
        output_dir=Path(args.output_dir),
        private=not args.public,
        push_to_hub=not args.skip_hub_push,
        output_family=args.output_family,
        data_version=args.data_version,
        steps=args.steps,
    )
    for folder in folders:
        print("Built", folder)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
