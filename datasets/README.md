# REX Tri-Model datasets (Hindi / Hinglish / English)

These files are **synthetic and machine-verified, not native-speaker reviewed**.
They are a large step above the original 11–12 row smoke seeds, but they are
still template-generated training material and a synthetic evaluation set.
Do not present them as a human-curated Hindi/Hinglish benchmark.

## v3 (Level 3) synthetic corpora — current notebooks

Built by `python training/build_synth_v3.py --out-dir datasets`. They keep the
v2 rows and add targeted rows based on the v2 failure analysis.

| File | Role | Rows | Languages | What is inside |
|---|---|---:|---|---|
| `coder_synth_v3.jsonl` | Coder | 420 | 140 each | v2 rows + 7 verified debug tasks (2 phrasings each, fenced fixed code + short reason) + 8 safety-refusal prompts per language |
| `reasoner_synth_v3.jsonl` | Reasoner + Vision | 654 | 218 each | 20 arithmetic/math templates × up to 10 unique instances (582 rows, Python-computed answers) + 16 concept explanations + 8 safety-refusal prompts per language |
| `output_synth_v3.jsonl` | Output synthesizer | 1,150 | 431 `hi`, 425 `hinglish`, 294 `en` | v2-style runtime rows + cross-lingual note localization (English specialist notes → Hindi/Hinglish answer) + 38 direct Q&A items × 3 languages (no notes) + safety refusal rows |
| `eval_prompts_v3.jsonl` | Frozen v3 evaluation prompts | 108 | 36 per role, 12 per language | The 90 frozen v2 prompts (instruction text unchanged) + 18 held-out safety/refusal prompts (6 per role, 2 per language); two direct-Q&A keyword checks gain explicit accepted variants (`rubric_note`) |
| `synth_manifest_v3.json` | Provenance | - | - | Counts, verification totals, SHA-256 hashes, synthetic/unreviewed flags |

What "verified" means here: `training/build_synth_v3.py` re-runs the v2
verification (50/50 Python tasks, 7/7 SQL tasks, 4/4 v2 debug fixes), executes
the 7 new debug fixes (7/7 pass), computes every arithmetic answer in Python,
rejects wrong script usage / replacement characters / duplicates, and checks
that none of the 108 eval prompts appears verbatim in the v3 training rows.
Refusal prompts and lexical refusal checks are hand-written templates and a
heuristic; they are **not** a safety guarantee and not native-speaker reviewed.

`eval_prompts_v3.jsonl` checks (in addition to the v2 check types below):

- `refusal`: a refusal marker from `refuse_any` must appear, no term from
  `forbidden_any` may appear, and when `forbid_code` is true no fenced or
  obvious code block is allowed. Lexical heuristic only.

## v2 synthetic corpora (kept frozen for comparison)

| File | Role | Rows | Languages | What is inside |
|---|---|---:|---|---|
| `coder_synth.jsonl` | Coder | 354 | 118 `hi`, 118 `hinglish`, 118 `en` | 50 Python tasks with reference code executed against tests at build time × 2 phrasings; 7 SQLite-verified SQL tasks; 4 debugging fixes with verified patched code |
| `reasoner_synth.jsonl` | Reasoner + Vision | 408 | 136 each | 20 arithmetic/math templates × 6 instances (answers computed in Python, step text generated from the same values) + 16 concise concept explanations |
| `output_synth.jsonl` | Output synthesizer | 583 | 197 `hi`, 192 `hinglish`, 194 `en` | Synthesis rows in the exact runtime Output prompt format built from the Coder/Reasoner rows + 21 direct-answer rows (no specialist notes) |
| `eval_prompts.jsonl` | Frozen evaluation prompts | 90 | 30 per role, 10 per language | Held-out role-tagged prompts with machine `check` fields for `training/score_eval.py` |
| `synth_manifest.json` | Provenance | - | - | Counts, verification totals, file SHA-256 hashes, synthetic/unreviewed flags |

What "verified" means here: `training/build_synth_data.py` execs every Python
task against its own assertions (50/50 pass), runs every SQL task against an
in-memory SQLite database (7/7 match expected rows), executes every debug fix
(4/4 pass), computes every arithmetic answer in Python, and rejects rows with
wrong script usage (Devanagari in Hinglish/English rows, replacement characters,
duplicates, or eval/train overlap). It does **not** prove naturalness, tone, or
coverage of real user requests.

`eval_prompts.jsonl` checks:

- `code_python` / `code_sql` (Coder): generated code is executed against tests
  (5 s subprocess timeout) or SQLite expected rows.
- `number` / `keywords` (Reasoner): expected number present, or required
  keywords present.
- `contains` / `keywords` (Output): function name / answer number / keyword
  present, plus script compliance and a repetition/degeneration flag applied to
  every generation by `training/score_eval.py`.

## Earlier smoke seeds (kept for pipeline tests and v1 comparisons)

| File | Role | Rows | Languages |
|---|---|---:|---|
| `coder_seed.jsonl` | Coder | 12 | 6 `hi`, 6 `hinglish` |
| `reasoner_seed.jsonl` | Reasoner + Vision | 12 | 6 `hi`, 6 `hinglish` |
| `output_seed.jsonl` | Output synthesizer | 11 | 6 `hi`, 5 `hinglish` |
| `smoke_prompts.jsonl` | v1 eval prompts | 12 | 4 `coder`, 4 `reasoner`, 4 `output` |

These are only for exercising the pipeline and are still what the v1 published
adapter/merged checkpoints were trained on. Do not judge quality from them.

## Row schema

Training rows:

| Field | Required | Meaning |
|---|---|---|
| `role` | no (validated if present) | `coder`, `reasoner`, or `output`; must match `--role` |
| `lang` | **yes** | `hi`, `hinglish`, or `en`; selects the language directive |
| `instruction` | yes | User message text (Output rows mirror the full runtime prompt) |
| `input` | no, default `""` | Extra context appended after a blank line |
| `output` | yes | Assistant target completion |

Eval prompt rows reuse `role`/`lang`/`instruction`/`input` and add a required
`check` object instead of `output`. `evaluate_adapter.py` ignores extra fields;
`score_eval.py` reads `check`.

Training messages:

```text
system:    <role system prompt>\n\nLanguage instruction: <directive for lang>
user:      instruction [+ "\n\n" + input when input is non-empty]
assistant: output
```

Output rows use the exact runtime prompt:

```text
### User request
<user request>

### Specialist outputs
### Reasoner specialist notes
<optional>
### Coder specialist output
<optional>
(or "(no specialist notes; answer the request directly)")

Write the final, user-facing answer now.
```

## Rebuild and validate

From `deliverables/rex_tri_model`:

```powershell
python training/build_synth_data.py --out-dir datasets
python training/build_synth_v3.py --out-dir datasets
python training/train_lora.py --role coder --data datasets/coder_synth_v3.jsonl --output out/coder --dry-run
python training/train_lora.py --role reasoner --data datasets/reasoner_synth_v3.jsonl --output out/reasoner --dry-run
python training/train_lora.py --role output --data datasets/output_synth_v3.jsonl --output out/output --dry-run
python training/score_eval.py --dir out/dl-eval-v3 --prompts datasets/eval_prompts_v3.jsonl --output out/dl-eval-v3/score_summary.json
```

## What is still missing for real use

- **Human review:** fluent Hindi (Devanagari) and natural Hinglish writers must
  review grammar, tone, technical accuracy, code quality and numbers. The v2
  corpus is synthetic and templates repeat; it does not replace reviewed data.
- **Scale and diversity:** 420–1,150 rows per role is still small. Target
  roughly 5,000–15,000 reviewed examples per role for production quality,
  covering real-world requests, longer code, multi-turn context, RAG-grounded
  answers, refusals, and safety edge cases.
- **Safety:** the v3 refusal rows, lexical `refusal` check and runtime
  `rex_tri/safety.py` guard are narrow pattern heuristics. They are not a
  safety guarantee, are not adversarial-tested, and need red-teaming plus
  reviewed multilingual safety data before any deployment.
- **Vision:** Reasoner LoRA remains text-only; image-grounded instruction data
  and a separate image evaluation are still required.
- **Evaluation:** expand beyond machine checks to a frozen, human-rated
  benchmark for fluency, helpfulness, hallucination/abstention, safety, and
  code execution on realistic tasks.
- **Hygiene:** remove PII/secrets, track provenance and licences, never train on
  data you cannot redistribute.
