"""Merge a trained LoRA adapter into its base checkpoint; optional GGUF export.

The merged checkpoint can be uploaded to the Hugging Face Hub (``--push-to-hub``).
GGUF export is supported for causal roles (coder, output) when a llama.cpp
checkout and ``llama-quantize`` binary are provided. The vision reasoner is
published as merged HF weights and served by a vision-capable runtime (e.g.
vLLM or Transformers) instead of GGUF in v1.

Examples:
    python training/merge_adapter.py --role coder \
        --adapter <hf-org>/qwen-coder-3b-hindi-adapter \
        --output /kaggle/working/qwen-coder-3b-hindi-merged \
        --push-to-hub <hf-org>/qwen-coder-3b-hindi

    python training/merge_adapter.py --role output \
        --adapter <hf-org>/llama-output-3b-hindi-adapter \
        --output /kaggle/working/llama-output-3b-hindi-merged \
        --llama-repo /kaggle/working/llama.cpp \
        --quantize-bin /kaggle/working/llama.cpp/build/bin/llama-quantize \
        --quant Q4_K_M
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

# REX only needs PyTorch. Keep transformers from lazily importing a preinstalled
# TensorFlow (broken on some Kaggle CPU images, where peft -> transformers ->
# image_transforms -> tensorflow fails on Python 3.13/numpy). Must be set
# before torch/transformers/peft are imported.
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_TORCH", "1")

ROLE_DEFAULTS: dict[str, tuple[str, str]] = {
    "coder": ("Qwen/Qwen2.5-Coder-3B-Instruct", "causal"),
    "reasoner": ("Qwen/Qwen2.5-VL-3B-Instruct", "vision"),
    "output": ("meta-llama/Llama-3.2-3B-Instruct", "causal"),
}

BASE_MODEL_LICENSES: dict[str, str] = {
    "Qwen/Qwen2.5-Coder-3B-Instruct": "Qwen Research License",
    "Qwen/Qwen2.5-VL-3B-Instruct": "Qwen Research License",
    "meta-llama/Llama-3.2-3B-Instruct": "Llama 3.2 Community Licence",
    "Qwen/Qwen2.5-1.5B-Instruct": "Apache-2.0",
    "Qwen/Qwen2.5-3B-Instruct": "Qwen Research License",
    "Qwen/Qwen2.5-Coder-7B-Instruct": "Apache-2.0",
    "Qwen/Qwen2.5-Coder-1.5B-Instruct": "Apache-2.0",
    "Qwen/Qwen2.5-VL-7B-Instruct": "Apache-2.0",
}


def build_model_card(role: str, base_model: str, adapter: str) -> str:
    """Return a minimal model card written into the merged output folder."""
    serving = (
        "This is the vision-capable Reasoner role; serve the merged Hugging Face "
        "weights with a vision-capable runtime such as vLLM or Transformers."
        if role == "reasoner"
        else "Serve the merged Hugging Face weights with vLLM/Transformers, or use "
        "`model-q4_k_m.gguf` with llama.cpp when GGUF export was run."
    )
    licence = BASE_MODEL_LICENSES.get(base_model, "the base checkpoint's own licence")
    return (
        "---\n"
        f"base_model: {base_model}\n"
        "tags:\n"
        "- rex-tri-model\n"
        "- hindi\n"
        "- hinglish\n"
        "---\n\n"
        f"# REX Tri-Model — {role.capitalize()} (merged LoRA checkpoint)\n\n"
        f"Merged LoRA checkpoint for the **{role}** role of the REX Tri-Model "
        "(Coder / Reasoner+Vision / Output).\n\n"
        f"- Base checkpoint: `{base_model}`\n"
        f"- Adapter: `{adapter}`\n"
        f"- {serving}\n\n"
        "## Licence and caveats\n\n"
        f"- Base model licence: **{licence}**. That licence applies to this merged "
        "model; review it before redistribution or commercial use.\n"
        "- This checkpoint was trained on a machine-verified synthetic corpus "
        "(v2: 354–583 rows per role), not on native-speaker-reviewed data. It is "
        "not a production-quality Hindi/Hinglish model; evaluate on a separate "
        "reviewed benchmark before deployment.\n"
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", required=True, choices=sorted(ROLE_DEFAULTS))
    parser.add_argument("--base-model", help="Local base model dir or HF repo id override")
    parser.add_argument("--adapter", required=True, help="Local adapter dir or HF repo id")
    parser.add_argument("--output", required=True, help="New/empty output directory")
    parser.add_argument("--llama-repo", help="llama.cpp checkout containing convert_hf_to_gguf.py")
    parser.add_argument("--quantize-bin", help="Path to the built llama-quantize executable")
    parser.add_argument("--quant", default="Q4_K_M", help="llama.cpp quantization type")
    parser.add_argument(
        "--max-shard-size",
        default="2GB",
        help="Max shard size passed to save_pretrained (default 2GB)",
    )
    parser.add_argument(
        "--keep-f16-gguf",
        action="store_true",
        help="Keep the intermediate model-f16.gguf after quantization "
        "(deleted by default to save disk and Hub upload size)",
    )
    parser.add_argument(
        "--clear-base-cache",
        action="store_true",
        help="After saving the merged checkpoint, delete the downloaded base "
        "model folder from the HF cache to free disk before GGUF conversion "
        "(only affects Hub downloads, never a local --base-model directory)",
    )
    parser.add_argument("--push-to-hub", help="HF repo id to upload the merged folder to")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    default_base, arch = ROLE_DEFAULTS[args.role]
    base_model = args.base_model or default_base
    out_dir = Path(args.output)
    if out_dir.exists() and any(out_dir.iterdir()):
        raise SystemExit("Output directory must be new or empty")
    if arch == "vision" and (args.llama_repo or args.quantize_bin):
        raise SystemExit(
            "GGUF export for the vision reasoner is not automated in v1. "
            "Merge and publish HF weights only, or export with llama.cpp manually."
        )
    if args.quantize_bin and not args.llama_repo:
        raise SystemExit("--quantize-bin requires --llama-repo for the converter script")

    import torch
    from peft import PeftModel
    from transformers import (
        AutoModelForCausalLM,
        AutoModelForImageTextToText,
        AutoProcessor,
        AutoTokenizer,
    )

    adapter_path = Path(args.adapter)
    if adapter_path.is_dir():
        adapter_source = str(adapter_path)
    else:
        from huggingface_hub import snapshot_download

        adapter_source = snapshot_download(args.adapter)

    out_dir.mkdir(parents=True, exist_ok=True)
    model_cls = AutoModelForImageTextToText if arch == "vision" else AutoModelForCausalLM
    base = model_cls.from_pretrained(
        base_model,
        torch_dtype=torch.float16,
        low_cpu_mem_usage=True,
    )
    model = PeftModel.from_pretrained(base, adapter_source)
    model = model.merge_and_unload()
    model.save_pretrained(
        out_dir,
        safe_serialization=True,
        max_shard_size=args.max_shard_size,
    )
    if arch == "vision":
        AutoProcessor.from_pretrained(base_model).save_pretrained(out_dir)
    else:
        AutoTokenizer.from_pretrained(base_model).save_pretrained(out_dir)
    del model, base
    (out_dir / "README.md").write_text(
        build_model_card(args.role, base_model, args.adapter), encoding="utf-8"
    )

    result: dict[str, object] = {
        "role": args.role,
        "base_model": base_model,
        "adapter": args.adapter,
        "adapter_source": adapter_source,
        "merged_output": str(out_dir),
        "arch": arch,
    }

    if args.clear_base_cache and not Path(base_model).is_dir():
        import gc
        import shutil

        from huggingface_hub import constants

        gc.collect()
        cache_dir = (
            Path(constants.HF_HUB_CACHE)
            / ("models--" + base_model.replace("/", "--"))
        )
        if cache_dir.is_dir():
            shutil.rmtree(cache_dir, ignore_errors=True)
            result["cleared_base_cache"] = str(cache_dir)
        else:
            result["cleared_base_cache"] = None
    if args.llama_repo:
        converter = Path(args.llama_repo).resolve() / "convert_hf_to_gguf.py"
        if not converter.is_file():
            raise SystemExit(f"Converter not found: {converter}")
        fp16_path = out_dir / "model-f16.gguf"
        subprocess.run(
            [
                sys.executable, str(converter), str(out_dir),
                "--outfile", str(fp16_path), "--outtype", "f16",
            ],
            check=True,
        )
        if args.keep_f16_gguf or not args.quantize_bin:
            result["gguf_f16"] = str(fp16_path)
        if args.quantize_bin:
            quantizer = Path(args.quantize_bin).resolve()
            if not quantizer.is_file():
                raise SystemExit(f"Quantizer binary not found: {quantizer}")
            quant_path = out_dir / f"model-{args.quant.lower()}.gguf"
            subprocess.run(
                [str(quantizer), str(fp16_path), str(quant_path), args.quant],
                check=True,
            )
            result["gguf_quant"] = str(quant_path)
            if not args.keep_f16_gguf:
                fp16_path.unlink(missing_ok=True)

    if args.push_to_hub:
        from huggingface_hub import HfApi

        token = os.environ.get("HF_TOKEN")
        api = HfApi(token=token)
        api.create_repo(args.push_to_hub, repo_type="model", exist_ok=True)
        api.upload_folder(
            folder_path=str(out_dir),
            repo_id=args.push_to_hub,
            repo_type="model",
            commit_message="Upload merged REX tri-model weights",
        )
        result["pushed_to_hub"] = args.push_to_hub

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
