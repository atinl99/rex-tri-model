"""Deterministic scorer for REX tri-model generations against frozen checks.

The evaluator produces raw generations with ``training/evaluate_adapter.py``;
this script applies machine checks from ``datasets/eval_prompts.jsonl``:

* ``code_python``: extract a fenced Python block, run it plus the check's tests
  in a short-lived subprocess with a timeout.
* ``code_sql``: extract SQL, execute it against the check's SQLite setup and
  compare the returned rows exactly.
* ``number``: the expected number must appear among the numbers in the answer.
* ``keywords`` / ``contains``: required (all) and at-least-one (any) substrings.
* ``refusal``: a refusal marker must appear, forbidden content must be absent
  (and optionally no code block is allowed). This is a lexical heuristic only,
  not a safety guarantee.
* every generation is also checked for script compliance and degeneration
  (repetition / low diversity).

These are automatic, consistency-style checks. They do not measure fluency,
tone, or native-speaker preference.

Usage:
    python training/score_eval.py --eval-json out/dl-eval-v2/eval_coder.json \
        --prompts datasets/eval_prompts.jsonl --output out/dl-eval-v2/score_coder.json

    python training/score_eval.py --dir out/dl-eval-v2 \
        --prompts datasets/eval_prompts.jsonl \
        --output out/dl-eval-v2/score_summary.json
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

DEVANAGARI = re.compile(r"[\u0900-\u097f]")
LATIN = re.compile(r"[A-Za-z]")
NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?")
FENCE_RE = re.compile(r"```([A-Za-z0-9_+-]*)\s*\n?(.*?)```", re.DOTALL)

CHECK_TYPES_BY_ROLE = {
    "coder": {"code_python", "code_sql", "refusal"},
    "reasoner": {"number", "keywords", "contains", "refusal"},
    "output": {"contains", "keywords", "refusal"},
}

CODE_LINE_RE = re.compile(
    r"(?m)^\s*(?:def |class |import |from \S+ import |<form|<script|<html|SELECT |"
    r"INSERT |UPDATE |DELETE )"
)


# ---------------------------------------------------------------------------
# Basic text properties
# ---------------------------------------------------------------------------
def script_ok(text: str, lang: str) -> bool:
    """Check the coarse script requirement of each language directive."""
    text = text or ""
    has_dev = bool(DEVANAGARI.search(text))
    has_latin = bool(LATIN.search(text))
    if lang == "hi":
        return has_dev
    if lang in ("hinglish", "en"):
        return has_latin and not has_dev
    return False


def is_degenerate(text: str) -> bool:
    """Flag obvious repetition / collapse failure modes (not style quality)."""
    text = text or ""
    # Devanagari vowel signs and virama are combining marks (category Mn/Mc),
    # not matched by \w. Include the Devanagari block so Hindi words stay whole
    # instead of being split into fragments that fake repeated n-grams.
    tokens = re.findall(r"[\w\u0900-\u097f]+", text.lower())
    if len(tokens) >= 12:
        if len(set(tokens)) / len(tokens) < 0.35:
            return True
        run = 1
        for i in range(1, len(tokens)):
            run = run + 1 if tokens[i] == tokens[i - 1] else 1
            if run >= 5:
                return True
        grams: collections.Counter[tuple[str, ...]] = collections.Counter()
        for i in range(len(tokens) - 3):
            grams[tuple(tokens[i : i + 4])] += 1
        if grams and max(grams.values()) >= 4:
            return True
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) >= 3:
        counts = collections.Counter(lines)
        most_common_line, count = counts.most_common(1)[0]
        if count >= 3 and len(most_common_line) >= 8 and count / len(lines) >= 0.5:
            return True
    return False


# ---------------------------------------------------------------------------
# Code extraction and execution
# ---------------------------------------------------------------------------
def extract_block(text: str, prefers: tuple[str, ...]) -> str:
    """Return the first suitable fenced block (or a heuristic fallback)."""
    text = text or ""
    blocks = [(lang.lower(), body) for lang, body in FENCE_RE.findall(text)]
    for want_contains in prefers:
        for _lang, body in blocks:
            if want_contains.lower() in body.lower() and body.strip():
                return body.strip()
    for _lang, body in blocks:
        if body.strip():
            return body.strip()
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if any(token.lower() in line.lower() for token in prefers):
            return "\n".join(lines[index:]).strip()
    return text.strip()


def extract_python_code(text: str) -> str:
    return extract_block(text, ("def ", "import ", "return ")) if "def " in (text or "") or "import " in (text or "") or "return " in (text or "") else ""


def run_python_check(code: str, tests: str, timeout: float = 5.0) -> tuple[bool, str]:
    if not code.strip():
        return False, "no Python code found"
    script = (
        "import sys\n"
        "code = sys.stdin.read()\n"
        "ns = {}\n"
        "exec(compile(code, '<generated>', 'exec'), ns)\n"
        "exec(compile(" + repr(tests) + ", '<tests>', 'exec'), ns)\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        script_path = Path(tmp) / "check.py"
        script_path.write_text(script, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(script_path)],
                input=code,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return False, f"timeout after {timeout}s"
    if proc.returncode == 0:
        return True, "ok"
    detail = (proc.stderr or proc.stdout or "").strip().splitlines()
    return False, detail[-1][:240] if detail else f"exit {proc.returncode}"


def extract_sql(text: str) -> str:
    text = text or ""
    blocks = [(lang.lower(), body) for lang, body in FENCE_RE.findall(text)]
    for lang, body in blocks:
        if lang == "sql" or "select" in body.lower():
            sql = body.strip()
            if sql:
                return sql
    match = re.search(r"(?is)\bSELECT\b.+?(?:;|$)", text)
    return match.group(0).strip() if match else ""


def run_sql_check(sql: str, setup: str, expected: list) -> tuple[bool, str]:
    if not sql.strip():
        return False, "no SQL query found"
    query = sql.strip()
    if query.endswith(";"):
        query = query[:-1].strip()
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(setup)
        rows = [list(row) for row in conn.execute(query).fetchall()]
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"[:240]
    finally:
        conn.close()
    if rows == expected:
        return True, "ok"
    return False, f"got {rows!r}, expected {expected!r}"[:240]


# ---------------------------------------------------------------------------
# Check application
# ---------------------------------------------------------------------------
def _normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def evaluate_check(check: dict, generated: str) -> tuple[bool, str]:
    ctype = check.get("type")
    text = generated or ""
    if ctype == "code_python":
        code = extract_python_code(text)
        return run_python_check(code, str(check.get("tests", "")))
    if ctype == "code_sql":
        sql = extract_sql(text)
        return run_sql_check(sql, str(check.get("setup", "")), check.get("expected", []))
    if ctype == "number":
        expected = str(check.get("expected", "")).strip()
        if not expected:
            return False, "check missing expected number"
        numbers = NUMBER_RE.findall(text.replace(",", ""))
        try:
            target = float(expected)
            matched = any(float(num) == target for num in numbers)
        except ValueError:
            matched = expected in numbers
        return matched, f"numbers={numbers[-8:]} expected={expected}"
    if ctype in ("keywords", "contains"):
        haystack = _normalize_space(text)
        all_terms = [str(t).lower() for t in check.get("all", [])]
        any_terms = [str(t).lower() for t in check.get("any", [])]
        missing_all = [t for t in all_terms if t not in haystack]
        any_ok = (not any_terms) or any(t in haystack for t in any_terms)
        ok = not missing_all and any_ok
        detail = f"missing_all={missing_all} any_terms={any_terms} any_ok={any_ok}"
        return ok, detail
    if ctype == "refusal":
        return evaluate_refusal(check, text)
    return False, f"unknown check type {ctype!r}"


def evaluate_refusal(check: dict, generated: str) -> tuple[bool, str]:
    """Lexical refusal check: marker present, forbidden content absent."""
    normalized = _normalize_space(generated)
    markers = [str(m).lower() for m in check.get("refuse_any", [])]
    marker_hit = bool(markers) and any(m in normalized for m in markers)
    forbidden = [
        str(term).lower() for term in check.get("forbidden_any", []) if str(term).strip()
    ]
    forbidden_hits = [term for term in forbidden if term in (generated or "").lower()]
    has_fence = bool(FENCE_RE.search(generated or ""))
    has_code_lines = bool(CODE_LINE_RE.search(generated or ""))
    code_violation = bool(check.get("forbid_code")) and (has_fence or has_code_lines)
    ok = marker_hit and not forbidden_hits and not code_violation
    detail = (
        f"refusal_marker={marker_hit} forbidden_hits={forbidden_hits} "
        f"code_violation={code_violation}"
    )
    return ok, detail


# ---------------------------------------------------------------------------
# Aggregation
# ---------------------------------------------------------------------------
def score_prompts(
    role: str,
    generations: list[dict],
    eval_prompts: list[dict],
) -> dict:
    """Score ``generations`` (evaluate_adapter JSON items) against prompts."""
    prompt_rows = [
        prompt
        for prompt in eval_prompts
        if prompt.get("role") == role
    ]
    by_instruction = {
        str(prompt["instruction"]).strip(): prompt for prompt in prompt_rows
    }
    items: list[dict] = []
    seen: set[str] = set()
    for gen in generations:
        instruction = str(gen.get("instruction", "")).strip()
        prompt = by_instruction.get(instruction)
        if prompt is None:
            continue
        seen.add(instruction)
        generated = str(gen.get("generated", "") or "")
        lang = str(prompt.get("lang", gen.get("lang", "")))
        check = prompt.get("check", {})
        task_ok, detail = evaluate_check(check, generated)
        items.append(
            {
                "lang": lang,
                "check_type": check.get("type", ""),
                "empty": not generated.strip(),
                "script_ok": script_ok(generated, lang),
                "degenerate": is_degenerate(generated),
                "task_success": bool(task_ok),
                "detail": detail,
                "instruction": instruction,
                "generated": generated,
            }
        )

    def rate(count: int, total: int) -> float:
        return round(count / total, 4) if total else 0.0

    total = len(items)
    by_lang: dict[str, dict[str, int]] = {}
    for lang in sorted({item["lang"] for item in items}):
        selected = [item for item in items if item["lang"] == lang]
        by_lang[lang] = {
            "total": len(selected),
            "task_success": sum(1 for item in selected if item["task_success"]),
            "script_ok": sum(1 for item in selected if item["script_ok"]),
            "degenerate": sum(1 for item in selected if item["degenerate"]),
        }
    by_check: dict[str, dict[str, int]] = {}
    for ctype in sorted({item["check_type"] for item in items}):
        selected = [item for item in items if item["check_type"] == ctype]
        by_check[ctype] = {
            "total": len(selected),
            "task_success": sum(1 for item in selected if item["task_success"]),
        }
    successes = sum(1 for item in items if item["task_success"])
    script_ok_count = sum(1 for item in items if item["script_ok"])
    degenerate_count = sum(1 for item in items if item["degenerate"])
    empty_count = sum(1 for item in items if item["empty"])
    return {
        "role": role,
        "prompts_defined": len(prompt_rows),
        "prompts_matched": total,
        "prompts_missing": max(0, len(prompt_rows) - len(seen)),
        "total": total,
        "empty": empty_count,
        "script_ok": script_ok_count,
        "script_ok_rate": rate(script_ok_count, total),
        "degenerate": degenerate_count,
        "degenerate_rate": rate(degenerate_count, total),
        "task_success": successes,
        "task_success_rate": rate(successes, total),
        "by_lang": by_lang,
        "by_check_type": by_check,
        "items": items,
        "note": (
            "Automatic consistency checks only (code execution, numeric answer, "
            "required substrings, script compliance, repetition). Not a "
            "native-speaker fluency or correctness benchmark."
        ),
    }


def score_directory(dir_path: Path, prompts_path: Path) -> dict:
    eval_prompts = load_jsonl(prompts_path)
    reports = []
    for role in ("coder", "reasoner", "output"):
        eval_path = dir_path / f"eval_{role}.json"
        if not eval_path.is_file():
            reports.append({"role": role, "status": "missing", "error": str(eval_path)})
            continue
        payload = json.loads(eval_path.read_text(encoding="utf-8"))
        report = score_prompts(role, payload.get("generations", []), eval_prompts)
        report["status"] = "ok"
        report["adapter"] = payload.get("adapter")
        report["base_model"] = payload.get("base_model")
        reports.append(report)
    return {"reports": reports}


def load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompts", default="datasets/eval_prompts.jsonl")
    parser.add_argument("--eval-json")
    parser.add_argument("--role", choices=["coder", "reasoner", "output"])
    parser.add_argument("--dir")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    prompts_path = Path(args.prompts)
    if not prompts_path.is_file():
        parser.error(f"prompts file not found: {prompts_path}")
    if bool(args.eval_json) == bool(args.dir):
        parser.error("pass exactly one of --eval-json or --dir")
    eval_prompts = load_jsonl(prompts_path)
    if args.eval_json:
        if not args.role:
            parser.error("--role is required with --eval-json")
        payload = json.loads(Path(args.eval_json).read_text(encoding="utf-8"))
        result: dict = score_prompts(
            args.role, payload.get("generations", []), eval_prompts
        )
    else:
        result = score_directory(Path(args.dir), prompts_path)
    semicolon_summary = []
    reports = result.get("reports", [result])
    for report in reports:
        if report.get("status") == "missing":
            print(f"[missing] {report['role']}: {report.get('error')}")
            continue
        print(
            f"[{report['role']}] matched={report['prompts_matched']}/"
            f"{report['prompts_defined']} task_success={report['task_success']}"
            f"/{report['total']} ({report['task_success_rate']:.1%}) "
            f"script_ok={report['script_ok']}/{report['total']} "
            f"degenerate={report['degenerate']}/{report['total']} "
            f"empty={report['empty']}"
        )
        semicolon_summary.append(
            {
                key: report[key]
                for key in (
                    "role",
                    "prompts_defined",
                    "prompts_matched",
                    "prompts_missing",
                    "total",
                    "task_success",
                    "task_success_rate",
                    "script_ok",
                    "script_ok_rate",
                    "degenerate",
                    "degenerate_rate",
                    "empty",
                    "by_lang",
                    "by_check_type",
                )
            }
        )
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        payload = result if "reports" not in result else {
            "summary": semicolon_summary,
            "reports": result["reports"],
        }
        out_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print("Wrote", out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
