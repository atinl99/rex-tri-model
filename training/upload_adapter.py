"""Publish a trained REX tri-model LoRA adapter to the Hugging Face Hub.

Uploads the adapter folder (plus ``metrics.json`` / ``run_config.json`` when
provided) and writes an honest model card: base-model licence metadata,
training configuration from the measured run, PEFT usage snippet and explicit
caveats that the seed data is a pipeline smoke test rather than a quality
benchmark.

Example:
    python training/upload_adapter.py --role coder \
        --adapter-dir out/coder/adapter --metrics out/coder/metrics.json \
        --run-config out/coder/run_config.json \
        --repo-id <hf-owner>/qwen-coder-3b-hindi-adapter

Use ``--dry-run`` to print/write the model card without network access.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from merge_adapter import BASE_MODEL_LICENSES, ROLE_DEFAULTS  # noqa: E402

# Licence metadata mirrors the base model cards on the Hugging Face Hub
# (checked against huggingface_hub model_info cardData).
BASE_MODEL_LICENSE_META: dict[str, dict[str, str]] = {
    "Qwen/Qwen2.5-Coder-3B-Instruct": {
        "license": "other",
        "license_name": "qwen-research",
        "license_link": "https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct/blob/main/LICENSE",
    },
    "Qwen/Qwen2.5-VL-3B-Instruct": {
        "license": "other",
        "license_name": "qwen-research",
        "license_link": "https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct/blob/main/LICENSE",
    },
    "Qwen/Qwen2.5-1.5B-Instruct": {
        "license": "apache-2.0",
        "license_name": "",
        "license_link": "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/blob/main/LICENSE",
    },
    "Qwen/Qwen2.5-3B-Instruct": {
        "license": "other",
        "license_name": "qwen-research",
        "license_link": "https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE",
    },
    "meta-llama/Llama-3.2-3B-Instruct": {
        "license": "llama3.2",
        "license_name": "",
        "license_link": "",
    },
}

ROLE_DISPLAY = {
    "coder": "Coder",
    "reasoner": "Reasoner + Vision",
    "output": "Output / Orchestrator",
}


def _front_matter_quote(value: str) -> str:
    """Quote a YAML scalar when needed (keep simple strings unquoted)."""
    if value and all(ch.isalnum() or ch in "-_./:" for ch in value):
        return value
    return json.dumps(value, ensure_ascii=False)


def build_adapter_card(
    role: str,
    base_model: str,
    repo_id: str,
    metrics: dict | None = None,
) -> str:
    """Return a Hugging Face model card for a REX role LoRA adapter."""
    licence = BASE_MODEL_LICENSES.get(base_model, "the base checkpoint's own licence")
    meta = BASE_MODEL_LICENSE_META.get(base_model, {})
    fm = [
        "---",
        f"base_model: {base_model}",
        "library_name: peft",
        "tags:",
        "- rex-tri-model",
        "- peft",
        "- lora",
        "- qlora",
        "- hindi",
        "- hinglish",
    ]
    if meta.get("license"):
        fm.append(f"license: {meta['license']}")
    if meta.get("license_name"):
        fm.append(f"license_name: {meta['license_name']}")
    if meta.get("license_link"):
        fm.append(f"license_link: {meta['license_link']}")
    fm.append("---")

    display = ROLE_DISPLAY.get(role, role)
    lines = [
        "\n".join(fm),
        "",
        f"# REX Tri-Model — {display} LoRA adapter (Hindi / Hinglish)",
        "",
        f"QLoRA adapter for the **{role}** role of the REX Tri-Model, a small "
        "three-model team (Coder, Reasoner+Vision, Output) with a deterministic "
        "router. The adapter must be loaded on top of the base checkpoint.",
        "",
        f"- Base checkpoint: `{base_model}`",
        f"- Base model licence: **{licence}** (applies to derivatives of the base; "
        "review before redistribution or commercial use)",
        f"- Adapter repo: `{repo_id}`",
        "- PEFT/LoRA format (`adapter_config.json` + `adapter_model.safetensors`)",
    ]

    if metrics:
        lines += ["", "## Measured run configuration", ""]
        for key in (
            "train_rows",
            "eval_rows",
            "train_examples",
            "eval_examples",
            "steps",
            "arch",
        ):
            if key in metrics:
                lines.append(f"- `{key}`: {metrics[key]}")
        train_metrics = metrics.get("train_metrics")
        if isinstance(train_metrics, dict):
            keys = sorted(
                k for k in train_metrics
                if k in ("train_loss", "train_runtime", "train_samples_per_second", "epoch")
            )
            if keys:
                lines.append(
                    "- training metrics: "
                    + ", ".join(f"`{k}={train_metrics[k]}`" for k in keys)
                )
        eval_metrics = metrics.get("eval_metrics")
        if isinstance(eval_metrics, dict) and "eval_loss" in eval_metrics:
            lines.append(f"- `eval_loss`: {eval_metrics['eval_loss']}")
        if metrics.get("note"):
            lines.append(f"- Run note: {metrics['note']}")

    lines += [
        "",
        "## What was trained",
        "",
        "- QLoRA (4-bit NF4 base weights, fp16 compute) with LoRA adapters on "
        "attention and MLP projection layers.",
        "- Training rows use the same system prompt and per-language directive "
        "format as the runtime router (Hindi in Devanagari; Hinglish in romanized "
        "script without Devanagari).",
        "- Chat-template prompt tokens are masked (`labels=-100`); only the "
        "assistant completion is supervised.",
    ]
    if role == "reasoner":
        lines.append(
            "- **v2 remains a text-only LoRA:** the vision tower was not fine-tuned "
            "and all training rows are text. Image/OCR/chart behaviour comes from "
            "the base checkpoint and must be validated separately."
        )
    if role == "output":
        lines.append(
            "- Output adapter prompts mirror the runtime specialist-notes wrapper "
            "(`### User request` / `### Specialist outputs` / final-answer request)."
        )

    if role == "reasoner":
        usage_snippet = [
            "import torch",
            "from peft import PeftModel",
            "from transformers import AutoModelForImageTextToText, AutoProcessor",
            "",
            f'model_id = "{base_model}"',
            "processor = AutoProcessor.from_pretrained(model_id)",
            "base = AutoModelForImageTextToText.from_pretrained(",
            "    model_id, torch_dtype=torch.float16, device_map=\"auto\"",
            ")",
            f'model = PeftModel.from_pretrained(base, "{repo_id}")',
            "model = model.merge_and_unload()  # optional: fold the LoRA weights",
        ]
    else:
        usage_snippet = [
            "import torch",
            "from peft import PeftModel",
            "from transformers import AutoModelForCausalLM, AutoTokenizer",
            "",
            f'model_id = "{base_model}"',
            "tokenizer = AutoTokenizer.from_pretrained(model_id)",
            "base = AutoModelForCausalLM.from_pretrained(",
            "    model_id, torch_dtype=torch.float16, device_map=\"auto\"",
            ")",
            f'model = PeftModel.from_pretrained(base, "{repo_id}")',
            "model = model.merge_and_unload()  # optional: fold the LoRA weights",
        ]
    lines += [
        "",
        "## Usage (PEFT)",
        "",
        "```python",
        *usage_snippet,
        "```",
        "",
    ]
    if role != "reasoner":
        lines += [
            "For the vision Reasoner role use `AutoProcessor` and "
            "`AutoModelForImageTextToText` instead of the causal classes.",
            "",
        ]
    lines += [
        "## Honest limitations",
        "",
        "- **Synthetic data, not a quality claim.** The v2 training run used a "
        "machine-verified synthetic corpus (354–583 rows per role; code/SQL "
        "executed against tests, arithmetic answers computed in Python) for 140 "
        "steps. It is still small, template-generated, and **not** reviewed by "
        "native Hindi/Hinglish speakers. Passing train/eval loss on synthetic "
        "rows is not a fluency or correctness benchmark; validate on a separate "
        "reviewed dataset before production use.",
        "- Language scope is Hindi, Hinglish and English; other languages are out "
        "of scope for this adapter.",
        "- These are general-purpose open-weight models without built-in "
        "moderation, live web research or tool execution. Add application-level "
        "safeguards and validate code/facts before relying on outputs.",
        "",
    ]
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", required=True, choices=sorted(ROLE_DEFAULTS))
    parser.add_argument("--base-model", help="Override the role's default base model id")
    parser.add_argument(
        "--adapter-dir", required=True, help="Local folder containing the PEFT adapter"
    )
    parser.add_argument("--metrics", help="Optional metrics.json from the training run")
    parser.add_argument("--run-config", help="Optional run_config.json from the run")
    parser.add_argument(
        "--repo-id",
        required=True,
        help="Hugging Face model repo id to publish to (or use with --dry-run)",
    )
    parser.add_argument(
        "--private",
        action="store_true",
        help="Create the repo as private (default: public)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate inputs and write/print the model card without uploading",
    )
    parser.add_argument(
        "--card-out",
        help="With --dry-run, write the generated model card to this path",
    )
    return parser.parse_args(argv)


def load_optional_json(path: str | None) -> dict | None:
    if not path:
        return None
    file_path = Path(path)
    if not file_path.is_file():
        raise SystemExit(f"JSON file not found: {path}")
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise SystemExit(f"Expected a JSON object in {path}")
    return data


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    default_base = ROLE_DEFAULTS[args.role][0]
    base_model = args.base_model or default_base
    adapter_dir = Path(args.adapter_dir)
    if not (adapter_dir / "adapter_config.json").is_file():
        raise SystemExit(
            f"Adapter folder must contain adapter_config.json: {adapter_dir}"
        )
    if not args.repo_id or "/" not in args.repo_id:
        raise SystemExit("--repo-id must look like <hf-owner>/<repo-name>")

    metrics = load_optional_json(args.metrics)
    run_config = load_optional_json(args.run_config)
    card = build_adapter_card(args.role, base_model, args.repo_id, metrics)

    if args.dry_run:
        if args.card_out:
            out = Path(args.card_out)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(card, encoding="utf-8")
            print("Wrote model card to", out)
        else:
            print(card)
        return 0

    from huggingface_hub import HfApi

    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp) / "staging"
        shutil.copytree(adapter_dir, staging)
        (staging / "README.md").write_text(card, encoding="utf-8")
        if metrics is not None:
            (staging / "metrics.json").write_text(
                json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        if run_config is not None:
            (staging / "run_config.json").write_text(
                json.dumps(run_config, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        api = HfApi()
        api.create_repo(
            repo_id=args.repo_id,
            repo_type="model",
            private=args.private,
            exist_ok=True,
        )
        api.upload_folder(
            folder_path=str(staging),
            repo_id=args.repo_id,
            repo_type="model",
            commit_message=f"Upload REX {args.role} LoRA adapter (Hindi/Hinglish)",
        )
    print(
        json.dumps(
            {
                "repo_id": args.repo_id,
                "role": args.role,
                "base_model": base_model,
                "private": args.private,
                "adapter_dir": str(adapter_dir),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
