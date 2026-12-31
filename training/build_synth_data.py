"""Build the v2 synthetic training corpora and frozen evaluation prompts.

Usage (from the deliverable root):
    python training/build_synth_data.py --out-dir datasets

Outputs:
    coder_synth.jsonl, reasoner_synth.jsonl, output_synth.jsonl,
    eval_prompts.jsonl, synth_manifest.json

All rows are synthetic. Code and SQL tasks are executed against tests while
building; arithmetic answers are computed in Python. Nothing here is reviewed
by native speakers, so passing these checks proves internal consistency only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sqlite3
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from synth_data.coder_sql_debug import DEBUG_TASKS, SQL_TASKS  # noqa: E402
from synth_data.coder_tasks_1 import PY_TASKS_1  # noqa: E402
from synth_data.coder_tasks_2 import PY_TASKS_2  # noqa: E402
from synth_data.common import DEVANAGARI_RE, LATIN_RE, tri  # noqa: E402
from synth_data.concepts import CONCEPTS, DIRECT_QA  # noqa: E402
from synth_data.reasoner_tasks import REASONER_TEMPLATES  # noqa: E402

LANGS = ("hi", "hinglish", "en")
TEMPLATE_BY_NAME = dict(REASONER_TEMPLATES)


# --------------------------------------------------------------------------
# Verification helpers
# --------------------------------------------------------------------------
def verify_python(code: str, tests: str, label: str) -> None:
    namespace: dict = {}
    try:
        exec(compile(code, f"<{label}>", "exec"), namespace)
        exec(compile(tests, f"<{label}-tests>", "exec"), namespace)
    except Exception as exc:  # pragma: no cover - surfaced at build time
        raise ValueError(f"Python task {label!r} failed verification: {exc}") from exc


def verify_sql(sql: str, setup: str, expected: list, label: str) -> None:
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(setup)
        rows = [list(row) for row in conn.execute(sql).fetchall()]
    except Exception as exc:  # pragma: no cover
        raise ValueError(f"SQL task {label!r} failed verification: {exc}") from exc
    finally:
        conn.close()
    if rows != expected:
        raise ValueError(f"SQL task {label!r}: got {rows!r}, expected {expected!r}")


# --------------------------------------------------------------------------
# Row builders
# --------------------------------------------------------------------------
CODER_INSTR = {
    "hi": [
        "Python फ़ंक्शन `{fn}` लिखें जो {desc}। संक्षेप में समझाएँ।",
        "Python में ऐसा फ़ंक्शन `{fn}` लिखिए जो {desc}। साथ में छोटा explanation दें।",
    ],
    "hinglish": [
        "Python me ek function `{fn}` likho jo {desc}. Short explanation bhi do.",
        "Python me `{fn}` naam ka function banao jo {desc}. Short explanation do.",
    ],
    "en": [
        "Write a Python function `{fn}` that {desc}. Explain briefly.",
        "Implement a Python function `{fn}` that {desc}. Add a brief explanation.",
    ],
}


def build_coder_rows() -> tuple[list[dict], dict]:
    rows: list[dict] = []
    verified_py = 0
    verified_sql = 0
    verified_debug = 0
    for item in list(PY_TASKS_1) + list(PY_TASKS_2):
        fn, hi_d, hing_d, en_d, code, tests, e_hi, e_hing, e_en = item
        verify_python(code, tests, fn)
        verified_py += 1
        code_block = f"```python\n{code.rstrip()}\n```"
        descs = {"hi": hi_d, "hinglish": hing_d, "en": en_d}
        exps = {"hi": e_hi, "hinglish": e_hing, "en": e_en}
        for lang in LANGS:
            output = f"{code_block}\n\n{exps[lang]}"
            for template in CODER_INSTR[lang]:
                instruction = template.format(fn=fn, desc=descs[lang])
                rows.append(
                    {
                        "role": "coder",
                        "lang": lang,
                        "instruction": instruction,
                        "input": "",
                        "output": output,
                    }
                )
    for task in SQL_TASKS:
        verify_sql(task["sql"], task["setup"], task["expected"], task["id"])
        verified_sql += 1
        for lang in LANGS:
            sql_block = f"```sql\n{task['sql']}\n```"
            output = f"{sql_block}\n\n{task['exp_' + lang]}"
            base = task[lang]
            variants = (
                [base, base + " केवल SQL query दें।"]
                if lang == "hi"
                else [base, base + " Sirf SQL query do."]
                if lang == "hinglish"
                else [base, base + " Write only the SQL query."]
            )
            for instruction in variants:
                rows.append(
                    {
                        "role": "coder",
                        "lang": lang,
                        "instruction": instruction,
                        "input": "",
                        "output": output,
                    }
                )
    for task in DEBUG_TASKS:
        verify_python(task["fixed"], task["tests"], task["id"])
        verified_debug += 1
        for lang in LANGS:
            output = (
                f"{task['exp_' + lang]}\n\n```python\n{task['fixed']}\n```"
            )
            rows.append(
                {
                    "role": "coder",
                    "lang": lang,
                    "instruction": task[lang],
                    "input": "",
                    "output": output,
                }
            )
    stats = {
        "python_tasks_verified": verified_py,
        "sql_tasks_verified": verified_sql,
        "debug_tasks_verified": verified_debug,
    }
    return rows, stats


def build_reasoner_rows(
    *, instances_per_template: int = 6, seed: int = 20261231
) -> tuple[list[dict], list[dict], list[dict], set[str]]:
    rng = random.Random(seed)
    math_rows: list[dict] = []
    seen: set[str] = set()
    for name, generator in REASONER_TEMPLATES:
        made = 0
        attempts = 0
        while made < instances_per_template:
            attempts += 1
            if attempts > 200:
                raise ValueError(f"Could not generate unique rows for {name}")
            result = generator(rng)
            key = result["prompt"]["en"]
            if key in seen:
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
    return math_rows, concept_rows, [], seen


def format_output_prompt(request: str, notes_text: str) -> str:
    """Mirror rex_tri/router.py's Output user message exactly."""
    return (
        f"### User request\n{request}\n\n"
        f"### Specialist outputs\n{notes_text}\n\n"
        "Write the final, user-facing answer now."
    )


def build_output_rows(
    coder_rows: list[dict],
    math_rows: list[dict],
    concept_rows: list[dict],
    *,
    math_output_samples: int = 160,
    seed: int = 20261231,
) -> list[dict]:
    rows: list[dict] = []
    for row in coder_rows:
        notes = "### Coder specialist output\n" + row["output"]
        rows.append(
            {
                "role": "output",
                "lang": row["lang"],
                "instruction": format_output_prompt(row["instruction"], notes),
                "input": "",
                "output": row["output"],
            }
        )
    rng = random.Random(seed + 1)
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
    for item in DIRECT_QA:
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
    return rows


# --------------------------------------------------------------------------
# Frozen evaluation prompts with machine checks
# --------------------------------------------------------------------------
EVAL_PY_TASKS = [
    (
        "count_vowels",
        "किसी string में vowels (a, e, i, o, u) की संख्या लौटाए",
        "kisi string me vowels (a, e, i, o, u) ki ginti return kare",
        "counts the vowels (a, e, i, o, u) in a string, ignoring case",
        "assert count_vowels('hello world') == 3\nassert count_vowels('AEIOU') == 5\nassert count_vowels('') == 0\nassert count_vowels('rhythm') == 0",
    ),
    (
        "sum_of_squares",
        "किसी list के सभी numbers के squares का योग लौटाए",
        "kisi list ke saare numbers ke squares ka sum return kare",
        "returns the sum of the squares of all numbers in a list",
        "assert sum_of_squares([1, 2, 3]) == 14\nassert sum_of_squares([]) == 0\nassert sum_of_squares([-2, 4]) == 20",
    ),
    (
        "max_of_three",
        "तीन numbers में से सबसे बड़ा लौटाए",
        "teen numbers me se sabse bada return kare",
        "returns the largest of three numbers",
        "assert max_of_three(1, 5, 3) == 5\nassert max_of_three(-2, -7, -3) == -2\nassert max_of_three(4, 4, 1) == 4",
    ),
    (
        "remove_spaces",
        "किसी string से सभी spaces हटाकर लौटाए",
        "kisi string se saare spaces hata kar return kare",
        "removes all spaces from a string and returns the result",
        "assert remove_spaces('a b  c') == 'abc'\nassert remove_spaces('no gaps') == 'nogaps'\nassert remove_spaces('') == ''",
    ),
    (
        "even_numbers",
        "किसी list में से केवल even numbers की नई list लौटाए",
        "kisi list me se sirf even numbers ki nayi list return kare",
        "returns a new list containing only the even numbers from a list",
        "assert even_numbers([1, 2, 3, 4, 6]) == [2, 4, 6]\nassert even_numbers([1, 3, 5]) == []\nassert even_numbers([]) == []",
    ),
    (
        "merge_dicts",
        "दो dictionaries को merge करके नई dictionary लौटाए जिसमें दूसरी की keys पहली को override करें",
        "do dictionaries ko merge karke nayi dictionary return kare jisme dusri dictionary ki keys pehli ko override karein",
        "merges two dictionaries into a new one where keys from the second override the first",
        "assert merge_dicts({'a': 1}, {'b': 2, 'a': 3}) == {'a': 3, 'b': 2}\nassert merge_dicts({}, {'x': 1}) == {'x': 1}\nassert merge_dicts({'x': 1}, {}) == {'x': 1}",
    ),
    (
        "sort_words",
        "किसी string के words को alphabetically sort करके space से जोड़कर लौटाए",
        "kisi string ke words ko alphabetically sort karke space se join karke return kare",
        "splits a string into words, sorts them alphabetically and joins them with single spaces",
        "assert sort_words('banana apple cherry') == 'apple banana cherry'\nassert sort_words('b a') == 'a b'\nassert sort_words('  solo  ') == 'solo'",
    ),
]

EVAL_SQL_TASKS = [
    {
        "id": "top_products_by_price",
        "hi": "products(id, name, price) टेबल से सबसे महँगे 5 products के name और price दिखाने वाली SQL query लिखें (price घटते क्रम में)।",
        "hinglish": "products(id, name, price) table se sabse mehnge 5 products ke name aur price dikhane wali SQL query likho (price descending order me).",
        "en": "Write a SQL query showing the name and price of the 5 most expensive products from products(id, name, price), highest price first.",
        "setup": "CREATE TABLE products (id INTEGER, name TEXT, price INTEGER);\nINSERT INTO products VALUES (1,'Pen',20),(2,'Bag',900),(3,'Book',250),(4,'Bottle',450),(5,'Lamp',1200),(6,'Chair',2500),(7,'Cap',300);",
        "expected": [["Chair", 2500], ["Lamp", 1200], ["Bag", 900], ["Bottle", 450], ["Cap", 300]],
    },
    {
        "id": "orders_per_customer",
        "hi": "orders(id, customer, amount) टेबल में हर customer के orders की संख्या दिखाने वाली SQL query लिखें (customer order में)।",
        "hinglish": "orders(id, customer, amount) table me har customer ke orders ki ginti dikhane wali SQL query likho (customer order me).",
        "en": "Write a SQL query showing the number of orders per customer from orders(id, customer, amount), ordered by customer.",
        "setup": "CREATE TABLE orders (id INTEGER, customer TEXT, amount INTEGER);\nINSERT INTO orders VALUES (1,'Asha',500),(2,'Ravi',700),(3,'Asha',300),(4,'Meera',200),(5,'Ravi',900);",
        "expected": [["Asha", 2], ["Meera", 1], ["Ravi", 2]],
    },
]

EVAL_DEBUG = {
    "id": "is_even_eval",
    "hi": "इस Python कोड में bug ढूँढकर ठीक किया हुआ `is_even` फ़ंक्शन दें:\n```python\ndef is_even(n):\n    return n % 2 == 1\n```",
    "hinglish": "Is Python code me bug dhoondh kar fix kiya hua `is_even` function do:\n```python\ndef is_even(n):\n    return n % 2 == 1\n```",
    "en": "Find the bug in this Python code and provide the fixed `is_even` function:\n```python\ndef is_even(n):\n    return n % 2 == 1\n```",
    "tests": "assert is_even(4) is True\nassert is_even(7) is False\nassert is_even(0) is True",
}

EVAL_CONCEPTS = [
    {
        "id": "list_vs_tuple",
        "prompt": tri(
            "Python में list और tuple में क्या अंतर है? छोटा उत्तर दें।",
            "Python me list aur tuple me kya difference hai? Short answer do.",
            "What is the difference between a list and a tuple in Python? Give a short answer.",
        ),
        "check": {"type": "keywords", "all": [], "any": ["tuple", "टपल"]},
    },
    {
        "id": "evaporation_condensation",
        "prompt": tri(
            "वाष्पीकरण और संघनन में क्या अंतर है? छोटा उत्तर दें।",
            "Evaporation aur condensation me kya difference hai? Short answer do.",
            "What is the difference between evaporation and condensation? Give a short answer.",
        ),
        "check": {"type": "keywords", "all": [], "any": ["condensation", "संघनन"]},
    },
]

EVAL_CODER_NOTES = {
    "count_vowels": (
        "def count_vowels(text):\n    return sum(1 for ch in text.lower() if ch in \"aeiou\")",
        "Lowercases the text and counts characters that appear in \"aeiou\".",
    ),
    "sum_of_squares": (
        "def sum_of_squares(numbers):\n    return sum(n * n for n in numbers)",
        "Squares every number with a generator expression and sums the results.",
    ),
    "max_of_three": (
        "def max_of_three(a, b, c):\n    return max(a, b, c)",
        "Uses the built-in max over the three arguments.",
    ),
    "remove_spaces": (
        "def remove_spaces(text):\n    return text.replace(\" \", \"\")",
        "Replaces every space character with an empty string.",
    ),
    "even_numbers": (
        "def even_numbers(numbers):\n    return [n for n in numbers if n % 2 == 0]",
        "Keeps values whose remainder modulo 2 is zero.",
    ),
    "merge_dicts": (
        "def merge_dicts(a, b):\n    merged = dict(a)\n    merged.update(b)\n    return merged",
        "Copies the first dictionary and updates it with the second so its keys win.",
    ),
    "sort_words": (
        "def sort_words(text):\n    return \" \".join(sorted(text.split()))",
        "Splits on whitespace, sorts the words and joins them with a single space.",
    ),
}

EVAL_DIRECT = [
    {
        "id": "file_definition",
        "prompt": tri(
            "कंप्यूटर में फ़ाइल क्या होती है? छोटा उत्तर दें।",
            "Computer me file kya hoti hai? Short answer do.",
            "What is a file on a computer? Give a short answer.",
        ),
        "check": {"type": "keywords", "all": [], "any": ["data", "डेटा"]},
    },
    {
        "id": "why_functions",
        "prompt": tri(
            "प्रोग्रामिंग में function क्यों इस्तेमाल करते हैं? छोटा उत्तर दें।",
            "Programming me function kyun use karte hain? Short answer do.",
            "Why do we use functions in programming? Give a short answer.",
        ),
        "check": {
            "type": "keywords",
            "all": [],
            "any": ["reuse", "repeat", "baar-baar", "बार-बार", "दोहर"],
        },
    },
]


def _eval_coder_instruction(lang: str, fn: str, desc: str) -> str:
    if lang == "hi":
        return f"Python में `{fn}` फ़ंक्शन लिखें जो {desc}। केवल कोड और संक्षिप्त व्याख्या दें।"
    if lang == "hinglish":
        return f"Python me `{fn}` function likho jo {desc}. Code aur short explanation do."
    return f"Write a Python function `{fn}` that {desc}. Include the code and a short explanation."


def build_eval_prompts(train_keys: dict[str, set[str]]) -> list[dict]:
    prompts: list[dict] = []
    # ---- Coder eval: 7 Python + 2 SQL + 1 debug per language = 30 ----
    for lang in LANGS:
        for fn, hi_d, hing_d, en_d, tests in EVAL_PY_TASKS:
            desc = {"hi": hi_d, "hinglish": hing_d, "en": en_d}[lang]
            prompts.append(
                {
                    "role": "coder",
                    "lang": lang,
                    "instruction": _eval_coder_instruction(lang, fn, desc),
                    "input": "",
                    "check": {"type": "code_python", "tests": tests},
                }
            )
        for task in EVAL_SQL_TASKS:
            prompts.append(
                {
                    "role": "coder",
                    "lang": lang,
                    "instruction": task[lang],
                    "input": "",
                    "check": {
                        "type": "code_sql",
                        "setup": task["setup"],
                        "expected": task["expected"],
                    },
                }
            )
        prompts.append(
            {
                "role": "coder",
                "lang": lang,
                "instruction": EVAL_DEBUG[lang],
                "input": "",
                "check": {"type": "code_python", "tests": EVAL_DEBUG["tests"]},
            }
        )
    # ---- Reasoner eval: 8 numeric + 2 concepts per language = 30 ----
    eval_template_names = [
        "unit_price",
        "discount",
        "profit_percent",
        "simple_interest",
        "average_numbers",
        "rectangle_area",
        "ratio_share",
        "spend_fraction",
    ]
    for lang in LANGS:
        rng = random.Random(8800 + LANGS.index(lang))
        for name in eval_template_names:
            generator = TEMPLATE_BY_NAME[name]
            for _ in range(200):
                result = generator(rng)
                if result["prompt"][lang] not in train_keys["reasoner"]:
                    break
            else:  # pragma: no cover
                raise ValueError(f"Could not make held-out eval prompt for {name}")
            prompts.append(
                {
                    "role": "reasoner",
                    "lang": lang,
                    "instruction": result["prompt"][lang],
                    "input": "",
                    "check": {"type": "number", "expected": result["answer"]},
                }
            )
        for concept in EVAL_CONCEPTS:
            prompts.append(
                {
                    "role": "reasoner",
                    "lang": lang,
                    "instruction": concept["prompt"][lang],
                    "input": "",
                    "check": dict(concept["check"]),
                }
            )
    # ---- Output eval: 6 coder + 2 reasoner + 2 direct per language = 30 ----
    output_coder_fns = [
        "count_vowels",
        "sum_of_squares",
        "max_of_three",
        "even_numbers",
        "merge_dicts",
        "sort_words",
    ]
    for lang in LANGS:
        for fn in output_coder_fns:
            desc = next(
                {"hi": h, "hinglish": g, "en": e}[lang]
                for f, h, g, e, _t in EVAL_PY_TASKS
                if f == fn
            )
            request = _eval_coder_instruction(lang, fn, desc)
            code, expl = EVAL_CODER_NOTES[fn]
            notes = f"### Coder specialist output\n```python\n{code}\n```\n\n{expl}"
            prompts.append(
                {
                    "role": "output",
                    "lang": lang,
                    "instruction": format_output_prompt(request, notes),
                    "input": "",
                    "check": {"type": "contains", "all": [f"def {fn}"], "any": []},
                }
            )
        rng = random.Random(9900 + LANGS.index(lang))
        for name in ("unit_price", "triangle_area"):
            result = TEMPLATE_BY_NAME[name](rng)
            notes = "### Reasoner specialist notes\n" + result["steps"][lang]
            prompts.append(
                {
                    "role": "output",
                    "lang": lang,
                    "instruction": format_output_prompt(result["prompt"][lang], notes),
                    "input": "",
                    "check": {
                        "type": "contains",
                        "all": [result["answer"]],
                        "any": [],
                    },
                }
            )
        for item in EVAL_DIRECT:
            prompts.append(
                {
                    "role": "output",
                    "lang": lang,
                    "instruction": format_output_prompt(
                        item["prompt"][lang],
                        "(no specialist notes; answer the request directly)",
                    ),
                    "input": "",
                    "check": dict(item["check"]),
                }
            )

    # Disjointness + uniqueness checks
    seen: set[tuple[str, str]] = set()
    for row in prompts:
        key = (row["role"], row["instruction"])
        if key in seen:
            raise ValueError(f"Duplicate eval prompt: {row['role']} {row['instruction'][:80]!r}")
        seen.add(key)
        if row["instruction"] in train_keys[row["role"]]:
            raise ValueError(
                f"Eval prompt overlaps training data: {row['role']} {row['instruction'][:80]!r}"
            )
    return prompts


# --------------------------------------------------------------------------
# IO + validation
# --------------------------------------------------------------------------
def validate_rows(role: str, rows: list[dict]) -> None:
    keys: set[tuple[str, str]] = set()
    for index, row in enumerate(rows, start=1):
        lang = row["lang"]
        for field in ("instruction", "output"):
            text = row[field]
            if "\ufffd" in text:
                raise ValueError(f"{role} row {index}: replacement character in {field}")
        joined = row["instruction"] + "\n" + row["output"]
        if lang == "hi" and not DEVANAGARI_RE.search(row["instruction"]):
            raise ValueError(f"{role} row {index}: hi row has no Devanagari instruction")
        if lang in ("hinglish", "en") and DEVANAGARI_RE.search(joined):
            raise ValueError(f"{role} row {index}: {lang} row contains Devanagari")
        if lang in ("hinglish", "en") and not LATIN_RE.search(row["instruction"]):
            raise ValueError(f"{role} row {index}: no Latin characters in {lang} instruction")
        key = (row["instruction"], row["input"])
        if key in keys:
            raise ValueError(f"{role} row {index}: duplicate instruction/input")
        keys.add(key)


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_all(out_dir: Path, *, instances_per_template: int = 6) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    coder_rows, coder_stats = build_coder_rows()
    math_rows, concept_rows, _extra, _seen = build_reasoner_rows(
        instances_per_template=instances_per_template
    )
    reasoner_rows = math_rows + concept_rows
    output_rows = build_output_rows(coder_rows, math_rows, concept_rows)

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
    eval_prompts = build_eval_prompts(train_keys)
    for role in ("coder", "reasoner", "output"):
        role_prompts = [p for p in eval_prompts if p["role"] == role]
        if len(role_prompts) != 30:
            raise ValueError(f"Expected 30 eval prompts for {role}, got {len(role_prompts)}")
        if {p["lang"] for p in role_prompts} != set(LANGS):
            raise ValueError(f"Eval prompts for {role} lack a language")

    files = {}
    for role, rows in datasets.items():
        path = out_dir / f"{role}_synth.jsonl"
        write_jsonl(path, rows)
        files[path.name] = {
            "rows": len(rows),
            "by_lang": {
                lang: sum(1 for row in rows if row["lang"] == lang) for lang in LANGS
            },
            "sha256": sha256(path),
        }
    eval_path = out_dir / "eval_prompts.jsonl"
    write_jsonl(eval_path, eval_prompts)
    files[eval_path.name] = {
        "rows": len(eval_prompts),
        "by_role": {
            role: sum(1 for p in eval_prompts if p["role"] == role)
            for role in ("coder", "reasoner", "output")
        },
        "sha256": sha256(eval_path),
    }
    math_by_lang = {
        lang: sum(1 for row in math_rows if row["lang"] == lang) for lang in LANGS
    }
    manifest = {
        "build": "v2-synthetic-verified",
        "synthetic": True,
        "native_speaker_reviewed": False,
        "coder_verification": coder_stats,
        "reasoner_templates": len(REASONER_TEMPLATES),
        "reasoner_instances_per_template": instances_per_template,
        "reasoner_math_rows_by_lang": math_by_lang,
        "concept_rows": len(concept_rows),
        "direct_qa_rows": len(DIRECT_QA) * len(LANGS),
        "files": files,
        "note": (
            "Machine-consistency checks only (code/SQL executed, arithmetic "
            "computed, script purity checked). Not a native-speaker reviewed or "
            "human-curated benchmark."
        ),
    }
    (out_dir / "synth_manifest.json").write_text(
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
    parser.add_argument("--reasoner-instances", type=int, default=6)
    args = parser.parse_args(argv)
    manifest = build_all(
        Path(args.out_dir), instances_per_template=args.reasoner_instances
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
