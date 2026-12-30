# REX Tri-Model seed datasets (Hindi / Hinglish)

These JSONL files are **pipeline smoke-test seeds, not production training data**.
They exist so the training scripts, router prompts, and Kaggle notebooks can be
exercised end to end. Do not judge Hindi/Hinglish quality from a model trained on
11–12 rows.

| File | Role | Rows | Languages |
|---|---|---:|---|
| `coder_seed.jsonl` | Coder | 12 | 6 `hi`, 6 `hinglish` |
| `reasoner_seed.jsonl` | Reasoner + Vision | 12 | 6 `hi`, 6 `hinglish` |
| `output_seed.jsonl` | Output synthesizer | 11 | 6 `hi`, 5 `hinglish` |
| `smoke_prompts.jsonl` | Eval prompts (all roles) | 12 | 4 `coder`, 4 `reasoner`, 4 `output` (6 `hi`, 6 `hinglish`) |

`smoke_prompts.jsonl` uses the same row schema plus a required `role` field and has
no `output` field; it is consumed only by `training/evaluate_adapter.py` (4 new
prompts per role, disjoint from the seed rows) to check generation plumbing. It is
not a scored benchmark.

All rows are synthetic examples written for this deliverable. They have not been
reviewed by native speakers or subject-matter experts.

## Row schema

Each line is one JSON object:

| Field | Required | Meaning |
|---|---|---|
| `role` | no (validated if present) | `coder`, `reasoner`, or `output`; must match `--role` |
| `lang` | **yes** | `hi`, `hinglish`, or `en` (case-insensitive); selects the language directive during training. Missing/unknown values are rejected |
| `instruction` | yes, non-empty | User message text fed to the role |
| `input` | no, default `""` | Extra context appended to `instruction` after a blank line |
| `output` | yes, non-empty | Assistant target completion |

Training row messages are built as:

```text
system:    <role system prompt>\n\nLanguage instruction: <directive for lang>
user:      instruction [+ "\n\n" + input when input is non-empty]
assistant: output
```

The role system prompts live in `../rex_tri/config.py` and
`../training/train_lora.py`; the language directives live in
`../rex_tri/language.py` and `../training/train_lora.py`. Tests enforce that the
two copies stay identical.

### Role prompt alignment

- **Coder / Reasoner rows:** `instruction` is the user request. At serving time
  the router may append specialist notes (for example image transcription before
  code); training rows do not include those notes.
- **Output rows:** `instruction` mirrors the runtime Output user message exactly:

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

This avoids training-serving prompt skew for the synthesizer role.

## What is missing for real use

Replace these seeds before making any quality claim. A minimal credible dataset:

- **Size:** roughly 5,000–15,000 reviewed examples per role, plus a separate
  held-out evaluation set that is never trained on.
- **Human review:** fluent Hindi (Devanagari) and natural Hinglish writers should
  review grammar, tone, technical accuracy, code correctness, and number accuracy.
- **Coverage:**
  - Coder: code generation, debugging, explanation, refactoring, SQL/shell/web,
    Hinglish comments and English identifiers kept intact.
  - Reasoner: math, logic, science, current-affairs-safe factual reasoning,
    tables/charts/screenshots. **Image-grounded examples need image inputs**;
    `train_lora.py` v1 is text-only for the Reasoner, so its vision tower is not
    fine-tuned and image tasks must be evaluated separately.
  - Output: synthesis from realistic Coder/Reasoner notes in the runtime format
    above, including refusals/caveats and "no specialist notes" direct answers.
- **Hygiene:** remove PII/secrets, remove duplicates (`train_lora.py` rejects exact
  instruction/input duplicates), record provenance and licence compatibility,
  avoid copying copyrighted text or code you cannot redistribute.
- **Evaluation:** build a role-specific Hindi/Hinglish benchmark (accuracy, code
  pass rate, language compliance, hallucination/abstention, latency) and keep it
  frozen. The tiny `--eval-ratio` loss split is for training monitoring only.

## Quick validation

From `deliverables/rex_tri_model`:

```powershell
python training/train_lora.py --role coder --data datasets/coder_seed.jsonl --output out/coder --dry-run
python training/train_lora.py --role reasoner --data datasets/reasoner_seed.jsonl --output out/reasoner --dry-run
python training/train_lora.py --role output --data datasets/output_seed.jsonl --output out/output --dry-run
```

Kaggle training notebooks expect the three `*_seed.jsonl` files in a mounted
Kaggle Dataset named `rex-tri-datasets`; the evaluation kernel also uses
`smoke_prompts.jsonl` from the same dataset (or edit `DATA`/`DATASET_DIR` in the
notebooks to point at your reviewed files). See the root `README.md` for the full
workflow.
