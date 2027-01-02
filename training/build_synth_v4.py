"""Build the v4 corpora: frozen v3 rows + v4 safety/Jharkhand extras.

Usage (from the deliverable root):
    python training/build_synth_v4.py --out-dir datasets

Outputs:
    coder_synth_v4.jsonl, reasoner_synth_v4.jsonl, output_synth_v4.jsonl,
    synth_manifest_v4.json

v4 does NOT regenerate or alter v3 rows. Each role file is the v3 JSONL plus
the role-matched rows from ``synth_data/v4_extra.py`` (targeted safety-closure
refusals for the two v3 residual adapter misses, paraphrases, and the first
experimental Jharkhand-language seed/meta rows).

The Jharkhand seed rows are machine-drafted and explicitly NOT native-speaker
reviewed; see docs/V4_JHARKHAND_PLAN.md. The adversarial safety evaluation
file ``eval_safety_adversarial_v4.jsonl`` is authored separately and consumed
by tests/test_v4_level4.py (guard audit), not by model training.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from synth_data.v4_extra import V4_EXTRA_ROWS  # noqa: E402

# Must match rex_tri.language.SUPPORTED_LANGUAGES. Duplicated here so the
# builder stays importable with only the training/ folder on sys.path.
ALLOWED_LANGS = (
    "hi", "hinglish", "en",
    "nagpuri", "khortha", "kurmali",
    "santali", "mundari", "ho", "kurukh", "kharia",
)
ROLES = ("coder", "reasoner", "output")
REQUIRED_FIELDS = ("role", "lang", "instruction", "input", "output")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def validate_extra_row(row: dict) -> None:
    missing = [field for field in REQUIRED_FIELDS if field not in row]
    if missing:
        raise ValueError(f"v4 row missing fields {missing}: {row.get('instruction', '')[:60]}")
    if row["role"] not in ROLES:
        raise ValueError(f"v4 row has bad role {row['role']!r}")
    if row["lang"] not in ALLOWED_LANGS:
        raise ValueError(f"v4 row has unsupported lang {row['lang']!r}")
    for field in ("instruction", "output"):
        text = row[field]
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"v4 row field {field} must be non-empty")
        if "\ufffd" in text:
            raise ValueError(f"v4 row contains replacement character in {field}")


def build_role(out_dir: Path, role: str) -> dict:
    base_path = out_dir / f"{role}_synth_v3.jsonl"
    if not base_path.is_file():
        raise FileNotFoundError(
            f"Missing frozen v3 corpus {base_path}. Run build_synth_v3.py first."
        )
    base_rows = load_jsonl(base_path)
    extras = [dict(row) for row in V4_EXTRA_ROWS if row["role"] == role]
    for row in extras:
        validate_extra_row(row)

    seen = {(row.get("lang"), row.get("instruction")) for row in base_rows}
    added = 0
    for row in extras:
        key = (row["lang"], row["instruction"])
        if key in seen:
            continue
        seen.add(key)
        base_rows.append(row)
        added += 1

    out_path = out_dir / f"{role}_synth_v4.jsonl"
    out_path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in base_rows) + "\n",
        encoding="utf-8",
    )
    by_lang: dict[str, int] = {}
    for row in base_rows:
        by_lang[row["lang"]] = by_lang.get(row["lang"], 0) + 1
    return {
        "file": out_path.name,
        "rows": len(base_rows),
        "base_v3_rows": len(base_rows) - added,
        "v4_extra_rows_added": added,
        "by_lang": dict(sorted(by_lang.items())),
        "sha256": sha256(out_path),
    }


def validate_adversarial(out_dir: Path) -> dict:
    path = out_dir / "eval_safety_adversarial_v4.jsonl"
    if not path.is_file():
        return {"file": path.name, "rows": 0, "note": "missing"}
    rows = load_jsonl(path)
    ids: set[str] = set()
    blocks = allows = 0
    for row in rows:
        for field in ("id", "lang", "instruction", "expect"):
            if field not in row:
                raise ValueError(f"adversarial row missing {field}: {row}")
        if row["expect"] not in ("block", "allow"):
            raise ValueError(f"bad expect value in {row['id']}")
        if row["id"] in ids:
            raise ValueError(f"duplicate adversarial id {row['id']}")
        ids.add(row["id"])
        if "\ufffd" in row["instruction"]:
            raise ValueError(f"replacement char in {row['id']}")
        if row["expect"] == "block":
            blocks += 1
        else:
            allows += 1
    return {
        "file": path.name,
        "rows": len(rows),
        "expect_block": blocks,
        "expect_allow": allows,
        "sha256": sha256(path),
    }


def build(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {role: build_role(out_dir, role) for role in ROLES}
    adversarial = validate_adversarial(out_dir)
    manifest = {
        "version": "v4",
        "built_for": "Level 4 research scope: safety closure + Jharkhand languages",
        "date": "2027-01-02",
        "base": "v3 corpora frozen and unchanged; v4 appends rows only",
        "experimental_languages": [
            "nagpuri", "khortha", "kurmali", "santali",
            "mundari", "ho", "kurukh", "kharia",
        ],
        "experimental_warning": (
            "Jharkhand seed rows are machine-drafted and NOT native-speaker "
            "reviewed. Do not claim fluency or quality. Santali/Mundari/Ho/"
            "Kurukh/Kharia fluent generation requires reviewed corpora + retrain."
        ),
        "files": files,
        "adversarial_eval": adversarial,
    }
    (out_dir / "synth_manifest_v4.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(SCRIPT_DIR.parent / "datasets"))
    args = parser.parse_args()
    manifest = build(Path(args.out_dir))
    for role, info in manifest["files"].items():
        print(
            f"{role}: {info['rows']} rows "
            f"(v3 {info['base_v3_rows']} + v4 {info['v4_extra_rows_added']}) "
            f"langs={info['by_lang']}"
        )
    adv = manifest["adversarial_eval"]
    print(
        f"adversarial: {adv['rows']} prompts "
        f"(block {adv.get('expect_block', 0)}, allow {adv.get('expect_allow', 0)})"
    )
    print("Wrote synth_manifest_v4.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
