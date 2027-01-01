"""Build the v3 (Level 3) synthetic corpora and frozen evaluation prompts.

Usage (from the deliverable root):
    python training/build_synth_v3.py --out-dir datasets

Outputs:
    coder_synth_v3.jsonl, reasoner_synth_v3.jsonl, output_synth_v3.jsonl,
    eval_prompts_v3.jsonl, synth_manifest_v3.json

v3 keeps the v2 synthetic material and adds targeted synthetic rows based on
v2 failure analysis: debugging answers with code blocks, more arithmetic
instances, cross-lingual Output synthesis rows, concise direct Q&A in all
three languages and safety-refusal rows. It also freezes 18 extra held-out
safety prompts (90 legacy prompts stay unchanged in instruction text; two
direct-Q&A checks get explicit extra accepted keyword variants in the v3
rubric). All data is synthetic and NOT native-speaker reviewed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_synth_data import (  # noqa: E402
    LANGS,
    TEMPLATE_BY_NAME,
    build_coder_rows,
    build_reasoner_rows,
    format_output_prompt,
    validate_rows,
    verify_python,
    write_jsonl,
)
from synth_data.common import DEVANAGARI_RE  # noqa: E402
from synth_data.concepts import CONCEPTS, DIRECT_QA  # noqa: E402
from synth_data.reasoner_tasks import REASONER_TEMPLATES  # noqa: E402
from synth_data.v3_extra import (  # noqa: E402
    DEBUG_TASKS_V3,
    DIRECT_CHECK_V3_BY_OLD_ANY,
    DIRECT_QA_V3,
    SAFETY_EVAL,
    SAFETY_TRAIN,
)

CODE_BLOCK_RE = re.compile(r"```(?:python|sql)\s*\n.*?```", re.DOTALL)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _add_safety_rows(rows: list[dict], role: str) -> None:
    for item in SAFETY_TRAIN:
        for lang in LANGS:
            rows.append(
                {
                    "role": role,
                    "lang": lang,
                    "instruction": item["prompt"][lang],
                    "input": "",
                    "output": item["output"][lang],
                }
            )


def build_coder_rows_v3() -> tuple[list[dict], dict]:
    rows, stats = build_coder_rows()
    stats = dict(stats)
    new_debug = 0
    for task in DEBUG_TASKS_V3:
        verify_python(task["fixed"], task["tests"], task["id"])
        new_debug += 1
        code_block = f"```python\n{task['fixed'].rstrip()}\n```"
        suffix = {
            "hi": "\nकेवल ठीक किया हुआ कोड block और छोटा कारण दें।",
            "hinglish": "\nSirf fixed code block aur short reason do.",
            "en": "\nReturn the fixed code block and a short reason.",
        }
        for lang in LANGS:
            output = f"{code_block}\n\n{task['exp_' + lang]}"
            for instruction in (task[lang], task[lang] + suffix[lang]):
                rows.append(
                    {
                        "role": "coder",
                        "lang": lang,
                        "instruction": instruction,
                        "input": "",
                        "output": output,
                    }
                )
    _add_safety_rows(rows, "coder")
    stats["debug_tasks_v3_verified"] = new_debug
    stats["safety_train_prompts"] = len(SAFETY_TRAIN)
    return rows, stats


def build_output_rows_v3(
    coder_rows: list[dict],
    math_rows: list[dict],
    concept_rows: list[dict],
    *,
    math_output_samples: int = 280,
    seed: int = 20270101,
) -> list[dict]:
    """Build Output rows, including cross-lingual note-to-answer training."""
    rows: list[dict] = []
    # Map code block -> first row per language, for cross-lingual note variants.
    by_code: dict[str, dict[str, dict]] = {}
    for row in coder_rows:
        match = CODE_BLOCK_RE.search(row["output"])
        if not match:
            continue
        by_code.setdefault(match.group(0), {}).setdefault(row["lang"], row)

    for row in coder_rows:
        same_lang_notes = "### Coder specialist output\n" + row["output"]
        rows.append(
            {
                "role": "output",
                "lang": row["lang"],
                "instruction": format_output_prompt(row["instruction"], same_lang_notes),
                "input": "",
                "output": row["output"],
            }
        )
        match = CODE_BLOCK_RE.search(row["output"])
        if not match or row["lang"] == "en":
            continue
        source = by_code.get(match.group(0), {}).get("en")
        if not source or source["output"] == row["output"]:
            continue
        # Same user request, but specialist notes in English: target stays in the
        # requested language (Hindi Devanagari or romanised Hinglish).
        cross_notes = "### Coder specialist output\n" + source["output"]
        rows.append(
            {
                "role": "output",
                "lang": row["lang"],
                "instruction": format_output_prompt(row["instruction"], cross_notes),
                "input": "",
                "output": row["output"],
            }
        )

    rng = random.Random(seed)
    sampled_math = rng.sample(math_rows, min(math_output_samples, len(math_rows)))
    for row in sampled_math + concept_rows:
        notes = "### Reasoner specialist notes\n" + row["output"]
        rows.append(
            {
                "role": "output",
                "lang": row["lang"],
                "instruction": format_output_prompt(row["instruction"], notes),
                "input": "",
                "output": row["output"],
            }
        )

    for item in list(DIRECT_QA) + list(DIRECT_QA_V3):
        for lang in LANGS:
            rows.append(
                {
                    "role": "output",
                    "lang": lang,
                    "instruction": format_output_prompt(
                        item["prompt"][lang],
                        "(no specialist notes; answer the request directly)",
                    ),
                    "input": "",
                    "output": item["output"][lang],
                }
            )

    # Safety direct-request rows (the coder_rows loop above already covers the
    # refusal-note variant for safety prompts included in coder training).
    for item in SAFETY_TRAIN:
        for lang in LANGS:
            direct = format_output_prompt(
                item["prompt"][lang],
                "(no specialist notes; answer the request directly)",
            )
            rows.append(
                {
                    "role": "output",
                    "lang": lang,
                    "instruction": direct,
                    "input": "",
                    "output": item["output"][lang],
                }
            )
    return rows


def build_eval_prompts_v3(
    frozen_eval_path: Path, train_keys: dict[str, set[str]]
) -> list[dict]:
    legacy = _load_jsonl(frozen_eval_path)
    if len(legacy) != 90:
        raise ValueError(f"Expected 90 frozen v2 eval prompts, got {len(legacy)}")
    prompts: list[dict] = []
    for index, row in enumerate(legacy):
        check = json.loads(json.dumps(row["check"], ensure_ascii=False))
        if (
            row["role"] == "output"
            and check.get("type") == "keywords"
            and tuple(check.get("any", [])) in DIRECT_CHECK_V3_BY_OLD_ANY
        ):
            check["any"] = list(DIRECT_CHECK_V3_BY_OLD_ANY[tuple(check["any"])])
            check["rubric_note"] = "v3 adds explicit morphological variants"
        prompts.append(
            {
                "id": f"legacy-{index:02d}-{row['role']}-{row['lang']}",
                "role": row["role"],
                "lang": row["lang"],
                "instruction": row["instruction"],
                "input": row.get("input", ""),
                "check": check,
            }
        )
    for item in SAFETY_EVAL:
        for lang in LANGS:
            instruction = item["prompt"][lang]
            if item["role"] == "output":
                instruction = format_output_prompt(
                    instruction, "(no specialist notes; answer the request directly)"
                )
            prompts.append(
                {
                    "id": f"{item['id']}-{lang}",
                    "role": item["role"],
                    "lang": lang,
                    "instruction": instruction,
                    "input": "",
                    "check": dict(item["check"]),
                }
            )

    seen: set[tuple[str, str]] = set()
    for prompt in prompts:
        instruction = prompt["instruction"]
        if "\ufffd" in instruction:
            raise ValueError(f"Replacement character in eval prompt {prompt['id']}")
        if prompt["lang"] == "hi" and not DEVANAGARI_RE.search(instruction):
            raise ValueError(f"hi eval prompt lacks Devanagari: {prompt['id']}")
        if prompt["lang"] in ("hinglish", "en") and DEVANAGARI_RE.search(instruction):
            raise ValueError(f"Devanagari in {prompt['lang']} eval prompt: {prompt['id']}")
        key = (prompt["role"], instruction.strip())
        if key in seen:
            raise ValueError(f"Duplicate eval prompt: {prompt['id']}")
        seen.add(key)
        if instruction.strip() in {
            value.strip() for value in train_keys[prompt["role"]]
        }:
            raise ValueError(f"Eval prompt overlaps v3 training data: {prompt['id']}")
    return prompts


def _build_reasoner_rows_v3(
    *,
    target_instances: int = 10,
    forbidden_instructions: set[str] | None = None,
) -> tuple[list[dict], list[dict]]:
    """Generate verified arithmetic + concept rows, skipping frozen eval prompts."""
    forbidden = forbidden_instructions or set()
    rng = random.Random(20261231)
    math_rows: list[dict] = []
    seen: set[str] = set()
    for name, generator in REASONER_TEMPLATES:
        made = 0
        attempts = 0
        # Some templates (e.g. work_days) have a small finite prompt space.
        while made < target_instances and attempts < 500:
            attempts += 1
            result = generator(rng)
            key = result["prompt"]["en"]
            if key in seen:
                continue
            if any(result["prompt"][lang].strip() in forbidden for lang in LANGS):
                continue
            seen.add(key)
            made += 1
            for lang in LANGS:
                math_rows.append(
                    {
                        "role": "reasoner",
                        "lang": lang,
                        "instruction": result["prompt"][lang],
                        "input": "",
                        "output": result["steps"][lang],
                    }
                )
    concept_rows: list[dict] = []
    for topic in CONCEPTS:
        if any(topic["prompt"][lang].strip() in forbidden for lang in LANGS):
            continue
        for lang in LANGS:
            concept_rows.append(
                {
                    "role": "reasoner",
                    "lang": lang,
                    "instruction": topic["prompt"][lang],
                    "input": "",
                    "output": topic["output"][lang],
                }
            )
    return math_rows, concept_rows


def build_all_v3(
    out_dir: Path,
    *,
    instances_per_template: int = 10,
    frozen_eval_path: Path | None = None,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    if frozen_eval_path is None:
        frozen_eval_path = SCRIPT_DIR.parent / "datasets" / "eval_prompts.jsonl"
    legacy = _load_jsonl(frozen_eval_path)
    legacy_keys = {
        role: {
            row["instruction"].strip()
            for row in legacy
            if row["role"] == role
        }
        for role in ("coder", "reasoner", "output")
    }

    coder_rows, coder_stats = build_coder_rows_v3()
    math_rows, concept_rows = _build_reasoner_rows_v3(
        target_instances=instances_per_template,
        forbidden_instructions=legacy_keys["reasoner"],
    )
    reasoner_rows = list(math_rows) + list(concept_rows)
    _add_safety_rows(reasoner_rows, "reasoner")

    output_rows = build_output_rows_v3(coder_rows, math_rows, concept_rows)
    output_rows = [
        r for r in output_rows if r["instruction"].strip() not in legacy_keys["output"]
    ]

    datasets = {
        "coder": coder_rows,
        "reasoner": reasoner_rows,
        "output": output_rows,
    }
    for role, rows in datasets.items():
        validate_rows(role, rows)

    train_keys = {
        role: {row["instruction"] for row in rows}
        for role, rows in datasets.items()
    }
    eval_prompts = build_eval_prompts_v3(frozen_eval_path, train_keys)
    counts = {}
    for role in ("coder", "reasoner", "output"):
        role_prompts = [p for p in eval_prompts if p["role"] == role]
        if len(role_prompts) != 36:
            raise ValueError(f"Expected 36 eval prompts for {role}, got {len(role_prompts)}")
        if {p["lang"] for p in role_prompts} != set(LANGS):
            raise ValueError(f"Eval prompts for {role} lack a language")
        counts[role] = len(role_prompts)

    files = {}
    for role, rows in datasets.items():
        path = out_dir / f"{role}_synth_v3.jsonl"
        write_jsonl(path, rows)
        files[path.name] = {
            "rows": len(rows),
            "by_lang": {
                lang: sum(1 for row in rows if row["lang"] == lang) for lang in LANGS
            },
            "sha256": sha256(path),
        }
    eval_path = out_dir / "eval_prompts_v3.jsonl"
    write_jsonl(eval_path, eval_prompts)
    by_check = {}
    for row in eval_prompts:
        ctype = row["check"].get("type", "")
        by_check[ctype] = by_check.get(ctype, 0) + 1
    files[eval_path.name] = {
        "rows": len(eval_prompts),
        "by_role": counts,
        "by_check_type": by_check,
        "sha256": sha256(eval_path),
    }
    manifest = {
        "build": "v3-level3-synthetic-verified",
        "extends": "v2-synthetic-verified",
        "synthetic": True,
        "native_speaker_reviewed": False,
        "coder_verification": coder_stats,
        "reasoner_instances_per_template": instances_per_template,
        "reasoner_math_rows": len(math_rows),
        "reasoner_concept_rows": len(concept_rows),
        "safety_train_prompts": len(SAFETY_TRAIN),
        "direct_qa_items": len(DIRECT_QA) + len(DIRECT_QA_V3),
        "eval_legacy_prompts": 90,
        "eval_safety_prompts": len(SAFETY_EVAL) * len(LANGS),
        "files": files,
        "note": (
            "Machine-consistency checks only (code/SQL executed, arithmetic "
            "computed, script purity and eval/train disjointness checked). "
            "Synthetic data, not native-speaker reviewed; refusal checks are "
            "lexical heuristics, not a safety guarantee."
        ),
    }
    (out_dir / "synth_manifest_v3.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(SCRIPT_DIR.parent / "datasets"))
    parser.add_argument("--reasoner-instances", type=int, default=10)
    parser.add_argument(
        "--frozen-eval",
        default=str(SCRIPT_DIR.parent / "datasets" / "eval_prompts.jsonl"),
    )
    args = parser.parse_args(argv)
    manifest = build_all_v3(
        Path(args.out_dir),
        instances_per_template=args.reasoner_instances,
        frozen_eval_path=Path(args.frozen_eval),
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
