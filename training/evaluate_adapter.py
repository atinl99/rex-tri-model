"""Generate smoke-test outputs from a trained REX tri-model role adapter.

This script is intentionally small: it loads the base checkpoint + LoRA adapter
on a CUDA GPU (4-bit NF4, same as training), runs greedy generation on the
held-out seed rows plus optional new prompts, and saves the raw outputs and
descriptive statistics. It is a plumbing/generation check, not a quality
benchmark. Use a reviewed, role-specific evaluation set before claiming quality.

Example (Kaggle GPU or local CUDA):
    python training/evaluate_adapter.py --role coder \
        --adapter <hf-owner>/qwen-coder-3b-hindi-adapter \
        --data datasets/coder_seed.jsonl \
        --extra-prompts datasets/smoke_prompts.jsonl \
        --output /kaggle/working/eval_coder.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# REX only needs PyTorch. Keep transformers from lazily importing a preinstalled
# TensorFlow (broken on some Kaggle images, where peft -> transformers ->
# image_transforms -> tensorflow fails on Python 3.13/numpy). Must be set
# before torch/transformers/peft are imported.
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_TORCH", "1")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_lora import (  # noqa: E402
    LANGUAGE_DIRECTIVES,
    ROLE_DEFAULTS,
    coerce_token_ids,
    load_rows,
    render_processor_prompt,
    system_prompt_for,
    validate_and_split,
)

DEVANAGARI = "[\u0900-\u097f]"


def build_generation_messages(row: dict[str, str], role: str) -> list[dict[str, str]]:
    """Build the same system+user prompt the runtime router sends (no answer)."""
    user_text = row["instruction"]
    if row.get("input"):
        user_text += "\n\n" + row["input"]
    return [
        {"role": "system", "content": system_prompt_for(role, row["lang"])},
        {"role": "user", "content": user_text},
    ]


def load_prompt_rows(path: str, role: str) -> list[dict[str, str]]:
    """Load new smoke prompts for ``role``; ``output`` is not required."""
    file_path = Path(path)
    if not file_path.is_file():
        raise ValueError(f"Prompt file not found: {path}")
    rows: list[dict[str, str]] = []
    for lineno, line in enumerate(
        file_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{lineno}: invalid JSON: {exc}") from exc
        if not isinstance(raw, dict):
            raise ValueError(f"{path}:{lineno}: expected a JSON object")
        row_role = str(raw.get("role") or "").strip().lower()
        if row_role and row_role != role:
            continue
        instruction = raw.get("instruction")
        extra_input = raw.get("input") or ""
        raw_lang = raw.get("lang")
        if not isinstance(instruction, str) or not instruction.strip():
            raise ValueError(f"{path}:{lineno}: 'instruction' must be a non-empty string")
        if not isinstance(extra_input, str):
            raise ValueError(f"{path}:{lineno}: 'input' must be a string when present")
        if not isinstance(raw_lang, str) or raw_lang.strip().lower() not in LANGUAGE_DIRECTIVES:
            raise ValueError(f"{path}:{lineno}: 'lang' must be hi, hinglish or en")
        rows.append(
            {
                "instruction": instruction.strip(),
                "input": extra_input.strip(),
                "lang": raw_lang.strip().lower(),
                "role": row_role,
            }
        )
    return rows


def select_holdout_rows(
    rows: list[dict[str, str]],
    role: str,
    *,
    seed: int = 42,
    eval_ratio: float = 0.1,
    all_rows: bool = False,
    limit: int = 0,
) -> list[dict[str, str]]:
    """Return held-out rows (default) or all rows, optionally truncated."""
    if all_rows:
        selected = list(rows)
    else:
        _train, selected = validate_and_split(
            rows,
            role,
            seed=seed,
            eval_ratio=eval_ratio,
            min_rows=8,
        )
    if limit > 0:
        selected = selected[:limit]
    return selected


def summarize_generations(generations: list[dict[str, object]]) -> dict[str, object]:
    """Describe generated text without inventing quality scores."""
    import re

    dev = re.compile(DEVANAGARI)
    by_lang: dict[str, int] = {}
    by_lang_devanagari: dict[str, int] = {}
    for item in generations:
        lang = str(item.get("lang", ""))
        text = str(item.get("generated", ""))
        by_lang[lang] = by_lang.get(lang, 0) + 1
        if dev.search(text):
            by_lang_devanagari[lang] = by_lang_devanagari.get(lang, 0) + 1
    total = len(generations)
    empty = sum(1 for item in generations if not str(item.get("generated", "")).strip())
    return {
        "total_generations": total,
        "empty_generations": empty,
        "by_lang": dict(sorted(by_lang.items())),
        "rows_with_devanagari_by_lang": dict(sorted(by_lang_devanagari.items())),
        "note": (
            "Descriptive smoke-test statistics only. Seed/smoke prompts are tiny "
            "and unreviewed; they do not establish Hindi/Hinglish quality."
        ),
    }


def encode_generation_prompt(
    template_owner,
    messages: list[dict[str, str]],
    *,
    is_processor: bool,
) -> list[int]:
    """Tokenize a chat prompt for generation, supporting vision processors."""
    if is_processor:
        text = render_processor_prompt(
            template_owner, messages, add_generation_prompt=True
        )
        return coerce_token_ids(
            template_owner.tokenizer(text, add_special_tokens=False)
        )
    return coerce_token_ids(
        template_owner.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_dict=True,
        )
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", required=True, choices=sorted(ROLE_DEFAULTS))
    parser.add_argument("--base-model", help="Override the role's default base model id")
    parser.add_argument("--adapter", required=True, help="Local adapter dir or HF repo id")
    parser.add_argument("--data", required=True, help="Role seed JSONL for the holdout split")
    parser.add_argument(
        "--extra-prompts",
        help="Optional JSONL of new prompts (same fields; output not required)",
    )
    parser.add_argument("--output", required=True, help="Path to write results JSON")
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--limit", type=int, default=0, help="0 = no limit")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--eval-ratio", type=float, default=0.1)
    parser.add_argument(
        "--all-rows",
        action="store_true",
        help="Evaluate all --data rows instead of only the holdout split",
    )
    args = parser.parse_args(argv)
    if args.max_new_tokens < 1:
        parser.error("--max-new-tokens must be positive")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    default_model, arch = ROLE_DEFAULTS[args.role]
    base_model = args.base_model or default_model
    rows = load_rows(args.data)
    holdout = select_holdout_rows(
        rows,
        args.role,
        seed=args.seed,
        eval_ratio=args.eval_ratio,
        all_rows=args.all_rows,
        limit=args.limit,
    )
    items = [
        {
            "split": "all_rows" if args.all_rows else "holdout",
            "lang": row["lang"],
            "instruction": row["instruction"],
            "input": row["input"],
            "reference_output": row["output"],
        }
        for row in holdout
    ]
    if args.extra_prompts:
        extra = load_prompt_rows(args.extra_prompts, args.role)
        if args.limit > 0:
            extra = extra[: args.limit]
        for row in extra:
            items.append(
                {
                    "split": "new_prompt",
                    "lang": row["lang"],
                    "instruction": row["instruction"],
                    "input": row["input"],
                    "reference_output": None,
                }
            )

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    import torch
    from peft import PeftModel
    from transformers import (
        AutoModelForCausalLM,
        AutoModelForImageTextToText,
        AutoProcessor,
        AutoTokenizer,
        BitsAndBytesConfig,
    )

    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU is required for adapter evaluation.")
    adapter_path = Path(args.adapter)
    if adapter_path.is_dir():
        adapter_source = str(adapter_path)
    else:
        from huggingface_hub import snapshot_download

        adapter_source = snapshot_download(args.adapter)

    is_vision = arch == "vision"
    processor = None
    if is_vision:
        processor = AutoProcessor.from_pretrained(base_model)
        tokenizer = processor.tokenizer
        template_owner = processor
    else:
        tokenizer = AutoTokenizer.from_pretrained(base_model)
        template_owner = tokenizer
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_use_double_quant=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
    )
    model_cls = AutoModelForImageTextToText if is_vision else AutoModelForCausalLM
    model = model_cls.from_pretrained(
        base_model,
        quantization_config=bnb_config,
        device_map="auto",
        torch_dtype=torch.float16,
    )
    model = PeftModel.from_pretrained(model, adapter_source)
    model.eval()
    device = next(model.parameters()).device

    generations: list[dict[str, object]] = []
    for index, item in enumerate(items, start=1):
        messages = build_generation_messages(item, args.role)
        input_ids = encode_generation_prompt(
            template_owner, messages, is_processor=is_vision
        )
        input_tensor = torch.tensor([input_ids], dtype=torch.long, device=device)
        attention_mask = torch.ones_like(input_tensor)
        with torch.no_grad():
            output_ids = model.generate(
                input_ids=input_tensor,
                attention_mask=attention_mask,
                max_new_tokens=args.max_new_tokens,
                do_sample=False,
                pad_token_id=tokenizer.pad_token_id,
                eos_token_id=tokenizer.eos_token_id,
            )
        new_tokens = output_ids[0][input_tensor.shape[1]:].tolist()
        generated = tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
        generations.append({**item, "generated": generated})
        print(f"[{index}/{len(items)}] {args.role} {item['split']} {item['lang']} -> {generated[:160]!r}")

    result = {
        "role": args.role,
        "base_model": base_model,
        "adapter": args.adapter,
        "source_split": "all_rows" if args.all_rows else f"holdout(seed={args.seed},ratio={args.eval_ratio})",
        "summary": summarize_generations(generations),
        "generations": generations,
    }
    out_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    print("Wrote", out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
