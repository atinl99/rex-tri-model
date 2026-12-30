---
title: "REX Tri-Model (Hindi / Hinglish)"
emoji: "🧩"
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 5.49.1
python_version: "3.12"
app_file: app.py
license: agpl-3.0
pinned: false
short_description: "Hindi/Hinglish Coder + Reasoner/Vision + Output team"
models:
  - Atinl99/qwen-coder-3b-hindi
  - Atinl99/qwen25-vl-3b-hindi
  - Atinl99/qwen-output-15b-hindi
---

# REX Tri-Model — Coder + Reasoner/Vision + Output (Hindi / Hinglish)

Three small open-weight LLMs split one job and hand notes to each other through a
deterministic router. Built for a community-scale Hindi / Hinglish assistant;
Nagpuri and other local languages are intentionally out of scope for this
deliverable.

| Role | Base checkpoint | Licence / access | Artifacts | Serving |
|---|---|---|---|---|
| **Coder** | `Qwen/Qwen2.5-Coder-3B-Instruct` | Ungated; **Qwen Research License** | LoRA → merged HF + GGUF `Q4_K_M` | `llama.cpp`, vLLM |
| **Reasoner + Vision** | `Qwen/Qwen2.5-VL-3B-Instruct` | Ungated; **Qwen Research License** | LoRA → merged HF only in v1 | vLLM / vision-capable HF runtime |
| **Output / Orchestrator** | `meta-llama/Llama-3.2-3B-Instruct` | **Gated** (accept licence); Llama 3.2 Community Licence | LoRA → merged HF + GGUF `Q4_K_M` | `llama.cpp`, vLLM |

> Licence note (checked against Hugging Face metadata): the two 3B Qwen defaults
> are **not Apache-2.0**; they use the Qwen Research License. Review the licence
> before any public or commercial deployment. Permissive alternatives are listed
> in [Model choices and licences](#model-choices-and-licences).
>
> **Actual Kaggle run in this workspace:** `--output-family qwen-1.5b` is used
> because the Kaggle account has no `HF_TOKEN` secret and Llama-3.2 is gated.
> The Output role trains on `Qwen/Qwen2.5-1.5B-Instruct` (ungated, Apache-2.0)
> and publishes `Atinl99/qwen-output-15b-hindi-adapter` /
> `Atinl99/qwen-output-15b-hindi`. The Llama-family repo names below remain the
> default template when the gated base is available.

## Published artifacts (Hugging Face)

| Role | LoRA adapter | Merged weights | Base checkpoint |
|---|---|---|---|
| **Coder** | [Atinl99/qwen-coder-3b-hindi-adapter](https://huggingface.co/Atinl99/qwen-coder-3b-hindi-adapter) | [Atinl99/qwen-coder-3b-hindi](https://huggingface.co/Atinl99/qwen-coder-3b-hindi) (HF + Q4_K_M GGUF) | `Qwen/Qwen2.5-Coder-3B-Instruct` (Qwen Research) |
| **Reasoner + Vision** | [Atinl99/qwen25-vl-3b-hindi-adapter](https://huggingface.co/Atinl99/qwen25-vl-3b-hindi-adapter) | [Atinl99/qwen25-vl-3b-hindi](https://huggingface.co/Atinl99/qwen25-vl-3b-hindi) (HF only) | `Qwen/Qwen2.5-VL-3B-Instruct` (Qwen Research) |
| **Output** | [Atinl99/qwen-output-15b-hindi-adapter](https://huggingface.co/Atinl99/qwen-output-15b-hindi-adapter) | [Atinl99/qwen-output-15b-hindi](https://huggingface.co/Atinl99/qwen-output-15b-hindi) (HF + Q4_K_M GGUF) | `Qwen/Qwen2.5-1.5B-Instruct` (Apache-2.0) |

Seed/smoke data mirror:
[Atinl99/rex-tri-datasets](https://huggingface.co/datasets/Atinl99/rex-tri-datasets)
(synthetic pipeline-test rows only, not a quality dataset). Every published
repo includes the inherited base `LICENSE` and a model card with the measured
smoke-run metrics and limitations.

**Live community demo (experimental):**
[Atinl99/rex-tri-model on Hugging Face Spaces](https://huggingface.co/spaces/Atinl99/rex-tri-model)
— runs the three merged role checkpoints in-process on ZeroGPU (Mode C). The UI
carries an experimental warning; read the quality limitations below before
using it.

**Source repository:**
[github.com/atinl99/rex-tri-model](https://github.com/atinl99/rex-tri-model)
— source, tests, Kaggle notebook builders and docs (work-only downloads,
caches and secrets are excluded).

## Current verification status

_Last updated: 2026-12-31._

- **Done and verified locally:** router, language detection, backends, CLI,
  in-process Transformers/ZeroGPU backend and runtime selection, Gradio Space
  app, training/evaluation/merge/upload scripts, Kaggle notebook +
  eval-kernel builders, seed datasets, documentation, and **110 passing unit
  tests** (stdlib `unittest` with mocked torch/transformers; no GPU or network
  required; optional Pillow tests skip if absent). Earlier verification also
  built the Gradio 5.49.1 UI in a clean temporary venv, tokenized every seed row
  with the real `Qwen/Qwen2.5-Coder-3B-Instruct` and
  `Qwen/Qwen2.5-VL-3B-Instruct` tokenizers with expected prompt masking, and
  fixed the real `transformers==4.51.3`
  `ProcessorMixin.apply_chat_template(tokenize=True)` crash on string content.
- **Real Kaggle runs (T4, private, `atinl99`):**
  - Training completed for all three roles on the 11–12 row smoke-seed files
    (60 epochs; this is a pipeline smoke test, not a quality benchmark):
    coder `Qwen2.5-Coder-3B` train_loss `0.0784` / eval_loss `3.817`;
    reasoner `Qwen2.5-VL-3B` text-only LoRA train_loss `0.0548` / eval_loss
    `6.360`; output `Qwen2.5-1.5B` (ungated `--output-family qwen-1.5b`)
    train_loss `0.1175` / eval_loss `6.217`.
  - Adapters are published public on Hugging Face with metrics, run config and
    honest model cards: `Atinl99/qwen-coder-3b-hindi-adapter`,
    `Atinl99/qwen25-vl-3b-hindi-adapter`,
    `Atinl99/qwen-output-15b-hindi-adapter`.
  - Merged repos — all three complete and verified on Hugging Face:
    `Atinl99/qwen25-vl-3b-hindi` (22 files; all 8 safetensors shards =
    7,509,335,752 bytes with index references all present;
    config/tokenizer/processor/LICENSE; enriched card);
    `Atinl99/qwen-coder-3b-hindi` (20 files; all 7 shards = 6,171,925,984
    bytes, index refs all present, `model-q4_k_m.gguf` = 1,929,911,392 bytes,
    config/tokenizer/LICENSE; enriched card); `Atinl99/qwen-output-15b-hindi`
    (17 files; all 4 shards = 3,087,466,288 bytes, index refs all present,
    `model-q4_k_m.gguf` = 986,055,040 bytes, config/tokenizer, base
    Apache-2.0 LICENSE; enriched card).
  - **Real adapter smoke evaluation completed** (`atinl99/rex-tri-eval`, GPU
    T4): 5 generations per role (1 held-out seed row + 4 new smoke prompts; 2
    Hindi, 3 Hinglish), 0 empty generations; raw generations and summary
    (`eval_coder.json`, `eval_reasoner.json`, `eval_output.json`,
    `summary.json`) were downloaded from the Kaggle kernel output and
    inspected locally (work-only, not committed). This is a
    plumbing/generation check, **not** a quality benchmark, and the observed
    generations show serious quality limits:
    - Coder produced plausible Python/SQL snippets in the expected script, but
      some explanations were inaccurate or garbled and generated code was not
      executed.
    - Reasoner got some arithmetic right (₹500 for 25% profit on ₹400; 60 cm²
      area and 34 cm perimeter) but also gave a wrong discount answer (20%
      discount at ₹640 answered as ₹3200), degenerated into repeated tokens on
      one Hinglish prompt, and answered one Hinglish prompt in English.
    - Output responses were often incoherent or mixed-language distorted even
      when the specialist notes contained usable facts; this adapter is not
      ready as a reliable user-facing assistant.
- **Provisioned remote:** private Kaggle dataset `atinl99/rex-tri-datasets`
  (3 seed files + 12-prompt `smoke_prompts.jsonl` + README) and public HF
  dataset <https://huggingface.co/datasets/Atinl99/rex-tri-datasets>.
- **ZeroGPU Space live and smoke-tested (2026-12-31):**
  [Atinl99/rex-tri-model](https://huggingface.co/spaces/Atinl99/rex-tri-model)
  is public, runtime `RUNNING` with requested hardware `zero-a10g`, and startup
  logs show all three merged repos loading and ZeroGPU packing 16.8 GB of model
  tensors. Free accounts are limited to 2 ZeroGPU Spaces; the existing private
  `Atinl99/rexintai` pilot was left untouched and the empty placeholder Space
  `Atinl99/chat` (default README only, no `app.py`, created 2026-09-07) was
  renamed to `Atinl99/rex-tri-model` (the old URL aliases to the new id). Two
  public Gradio API smoke calls succeeded:
  - Text code prompt (`hinglish`, auto route, asked to write a list-reverse
    function): Coder 4.05 s + Output 1.71 s, 10.0 s round trip; returned a
    plausible `reverse_list` snippet with a Hinglish explanation (code was not
    executed).
  - Synthetic image prompt (blue rectangle, red circle, green triangle):
    Reasoner/Vision 3.09 s correctly listed all three shapes; Output 4.16 s
    then produced incoherent, repetitive Hinglish text, matching the smoke-eval
    limitation above. Image upload, preprocessing and the vision path are
    validated end-to-end; this does not mean the Output model writes reliably.
  - Quota note: each route is wrapped in one `@spaces.GPU(duration=60)` call;
    on ZeroGPU RTX Pro 6000 hardware the 1.5 duration factor reserves about
    90 s per call from the free 5 min/day GPU quota shared by ZeroGPU Spaces on
    the account. Only these two calls were made for the checks.
- **Not measured / limitations:** the seed rows remain 11–12 synthetic rows per
  role; there is no native-speaker-reviewed Hindi/Hinglish benchmark, no
  code-execution evaluation, no vision-instruction training for the Reasoner
  adapter, and no production-readiness claim. Local llama.cpp generation was
  smoke-tested only with the base Qwen2.5-1.5B Q4_K_M GGUF through the CLI
  before fine-tuning; the published fine-tuned GGUFs were verified by size and
  shard index but were not executed locally. Hugging Face Inference Providers
  still cannot serve these custom fine-tunes (earlier token check returned 403
  insufficient permissions), so Mode B needs a provider that hosts them.
- **Accounts:** the existing `atinl99` Kaggle account (explicit
  `--allow-existing-account` opt-in), `Atinl99` HF user, and authorised
  `atinl99` GitHub account are used. No fake or second accounts were created.
  `kaggle/build_notebooks.py` refuses `atinl99` unless the opt-in flag is
  passed.

## Architecture

```text
user request (+ optional image)
        │
        ▼
deterministic router (plan_route)
  • language: hi | hinglish | en
  • flags: run_coder, run_reasoner, image_first
        │
        ├─ image attached ─────────► Reasoner reads image / transcribes first
        ├─ code intent + image ────► Reasoner notes → Coder
        ├─ code only ──────────────► Coder
        ├─ code + text reasoning ──► Coder → Reasoner reviews notes
        ├─ reasoning / math only ──► Reasoner
        └─ general chat ───────────► (no specialist)
        │
        ▼
Output model ALWAYS runs last
  receives: user request + specialist notes + language directive
        │
        ▼
single final answer in the requested language
```

Key behaviours implemented in `rex_tri/router.py`:

- **Language directive** is injected into every role's system prompt:
  `hi` → Devanagari Hindi, `hinglish` → romanized Hindi mixed with English (no
  Devanagari), `en` → English. Code/identifiers stay in English where natural.
- **Image invariant:** only the Reasoner has vision, so any attached image goes
  through the Reasoner first even when an explicit `task=coder` or `task=output`
  override is chosen.
- **Shared context:** Reasoner notes are passed to the Coder when both run;
  Coder + Reasoner notes are passed to the Output model, which writes the one
  user-facing answer and never exposes internal routing.
- **Deterministic, inspectable routing:** regex/heuristic intent detection, no
  hidden classifier. Override with `--task coder|reasoner|output|all` when the
  heuristic misses. Every response carries a `StepTrace` (role, model, elapsed
  seconds, raw specialist output) for debugging.
- **No "uncensored" claim and no live web research:** the models are
  general-purpose open weights without tool/browser access or a separate
  moderation layer. Outputs can be wrong; validate facts/code, inject verified
  retrieved context into the prompt if you need research, and add
  application-level safeguards/refusals for illegal or harmful requests in your
  deployment.

## Repository layout

```text
deliverables/rex_tri_model/
├── app.py                         # Gradio Space app (remote endpoints, HF providers, or local models)
├── requirements.txt               # Space / local-models dependencies
├── rex_tri/
│   ├── config.py                  # roles, base/default models, system prompts
│   ├── language.py                # Hindi/Hinglish/English detection + directives
│   ├── router.py                  # plan_route, TriModelRouter, TriResult/StepTrace
│   ├── backends.py                # OpenAI-compatible + HF Inference Providers
│   ├── local_backend.py           # in-process Transformers / ZeroGPU backend
│   ├── runtime.py                 # backend selection + env validation
│   └── cli.py, __main__.py        # `python -m rex_tri ...`
├── training/
│   ├── train_lora.py              # QLoRA for coder | reasoner | output (Kaggle/GPU)
│   ├── evaluate_adapter.py        # held-out + smoke-prompt generation check
│   ├── merge_adapter.py           # merge LoRA, optional GGUF, optional Hub publish
│   └── upload_adapter.py          # publish adapter + metrics + honest model card
├── kaggle/
│   ├── build_notebooks.py         # generates 6 kernels + metadata (placeholders)
│   ├── build_eval_kernel.py       # generates the GPU adapter evaluation kernel
│   └── kernels/                   # generated template kernels (re-run builder first)
├── datasets/
│   ├── README.md                  # schema, alignment, data-quality requirements
│   ├── coder_seed.jsonl           # 12 synthetic seed rows
│   ├── reasoner_seed.jsonl        # 12 synthetic seed rows
│   ├── output_seed.jsonl          # 11 synthetic seed rows (runtime prompt format)
│   └── smoke_prompts.jsonl        # 12 role-tagged prompts for eval (hi + hinglish)
├── tests/                         # 110 stdlib unit tests
├── .github/workflows/tests.yml    # CI: unit tests + byte-compile on push/PR
├── LICENSE                        # AGPL-3.0 (original code; models keep own licences)
├── .env.example                   # configuration reference (no secrets)
└── README.md                      # this file + HF Space front matter
```

## 1. Local tests

Run from `deliverables/rex_tri_model`:

```powershell
python -m unittest discover -s tests -v
python -m compileall -q .
```

No GPU, PyTorch, Gradio or network is required for these tests (the optional
Pillow image-decoding tests skip automatically if Pillow is not installed).
They cover language detection, route planning, pipeline order/context passing,
image data URLs, a fake OpenAI-compatible HTTP server, a mocked HF
`InferenceClient`, the local Transformers/ZeroGPU backend and backend-selection
rules (with mocked torch/transformers), dataset validation (including a check
that Hindi/Hinglish seed text is not mojibake-corrupted), label masking,
processor string-content handling, smoke prompt validity, dry-run CLI,
evaluation/upload helpers, merge/model-card validation, and generated Kaggle
notebook/metadata structure (including attached dataset sources).

## 2. Local serving and CLI

### Start three OpenAI-compatible servers

The merge kernels produce (actual Kaggle run uses the `qwen-1.5b` output family):

- `qwen-coder-3b-hindi/model-q4_k_m.gguf` (Coder)
- `qwen-output-15b-hindi/model-q4_k_m.gguf` (Output; `llama-output-3b-hindi/`
  for the default Llama-family template)
- `qwen25-vl-3b-hindi/` merged HF vision checkpoint (Reasoner, not GGUF in v1)

Example commands (adjust paths/GPU flags to your host):

```powershell
# Coder (GGUF; omit -ngl 99 on a CPU-only build)
llama-server -m .\models\qwen-coder-3b-hindi\model-q4_k_m.gguf `
  --alias rex-coder-hi --host 127.0.0.1 --port 8081 -ngl 99

# Output (GGUF) — use llama-output-3b-hindi if you trained the Llama family
llama-server -m .\models\qwen-output-15b-hindi\model-q4_k_m.gguf `
  --alias rex-output-hi --host 127.0.0.1 --port 8083 -ngl 99

# Reasoner + Vision (needs a vision-capable CUDA runtime such as vLLM)
vllm serve <hf-owner>/qwen25-vl-3b-hindi `
  --served-model-name rex-reasoner-hi --host 127.0.0.1 --port 8082
```

Approximate weight footprints: Coder `Q4_K_M` ≈ 2 GB; Qwen2.5-1.5B Output
`Q4_K_M` ≈ 1 GB (Llama-3.2-3B ≈ 2 GB); Reasoner merged fp16 ≈ 7.5 GB VRAM (or
less with 4-bit quantization supported by your runtime). A 16 GB GPU can host
all three only with care; otherwise split across hosts/CPU. Exact memory and
speed depend on sequence length, context and runtime version and have **not**
been benchmarked here.

### Point the router at the servers

The router defaults to `127.0.0.1:8081` / `8082` / `8083` with models
`rex-coder-hi` / `rex-reasoner-hi` / `rex-output-hi`. Override with environment
variables if needed (PowerShell):

```powershell
$env:REX_TRI_CODER_URL    = 'http://127.0.0.1:8081/v1'
$env:REX_TRI_REASONER_URL = 'http://127.0.0.1:8082/v1'
$env:REX_TRI_OUTPUT_URL   = 'http://127.0.0.1:8083/v1'
$env:REX_TRI_CODER_MODEL    = 'rex-coder-hi'
$env:REX_TRI_REASONER_MODEL = 'rex-reasoner-hi'
$env:REX_TRI_OUTPUT_MODEL   = 'rex-output-hi'
# Optional shared or per-role keys for your local servers:
# $env:REX_TRI_API_KEY = '...'
# $env:REX_TRI_CODER_API_KEY = '...'

python -m rex_tri "Python me list reverse karne ka function likho" --language hinglish
python -m rex_tri "5 कलमों की कीमत 60 रुपये है, चरणबद्ध हल दें" --language hi
python -m rex_tri --image .\chart.png "Is chart ka analysis karo" --language hinglish
python -m rex_tri --task coder "Write a binary search in Python" --json
python -m rex_tri --task all "Explain and code a thread-safe queue in Python"
```

Python API:

```python
from rex_tri import OpenAICompatBackend, TriModelRouter

router = TriModelRouter(OpenAICompatBackend.from_env())
result = router.route(
    "इस स्क्रीनशॉट में क्या गड़बड़ है?",
    image="screenshot.png",
    language="auto",  # or "hi", "hinglish", "en"
    task="auto",      # or "coder", "reasoner", "output", "all"
)
print(result.answer)
print(result.to_dict()["route"], [(s.role, s.elapsed_seconds) for s in result.steps])
```

`--backend hf` / `HuggingFaceBackend` calls Hugging Face Inference Providers via
`huggingface_hub.InferenceClient` (`HF_TOKEN`, optional
`REX_TRI_HF_PROVIDER`). Only models actually served by a supported provider can
be called this way; see the Space section caveat.

### In-process Transformers / ZeroGPU mode

When you have one CUDA GPU (for example a ZeroGPU Space), `LocalTransformersBackend`
loads all three role checkpoints in-process from the Hugging Face Hub and runs
them sequentially without any external endpoint:

```powershell
# GPU host with PyTorch + requirements.txt installed (or a ZeroGPU Space)
$env:REX_TRI_BACKEND = 'local-models'   # aliases: transformers, zerogpu
$env:REX_TRI_LOCAL_MAX_NEW_TOKENS = '384'
# Optional per-role repo overrides:
# $env:REX_TRI_CODER_MODEL = 'Atinl99/qwen-coder-3b-hindi'
# $env:REX_TRI_REASONER_MODEL = 'Atinl99/qwen25-vl-3b-hindi'
# $env:REX_TRI_OUTPUT_MODEL = 'Atinl99/qwen-output-15b-hindi'
python app.py
```

The defaults for this mode are the actual merged repos from the `Atinl99`
Kaggle run (override with `REX_TRI_<ROLE>_MODEL`). The backend uses
`AutoModelForCausalLM` + `AutoTokenizer` for Coder/Output and
`AutoModelForImageTextToText` + `AutoProcessor` for the vision Reasoner, in
`float16` on CUDA. On a ZeroGPU Space, `app.py` imports `spaces` before PyTorch,
loads the models on `cuda` at module scope, and wraps the whole multi-role route
in one `@spaces.GPU` call; set `REX_TRI_GPU_DURATION` if you need a different
per-request runtime budget (default 60 s). This mode needs roughly 17 GB of
model weights (about 34 GB peak disk while ZeroGPU packs/unpacks tensors) and a
CUDA GPU with enough VRAM; it has not been benchmarked here for throughput.

The scripts/app read real environment variables only — they do **not** auto-load
`.env`. Use `.env.example` as a reference and set values in your shell, Kaggle
secrets, or Space secrets/variables.

## 3. Hugging Face Space deployment

This folder is already Space-shaped (README front matter sets `sdk: gradio`,
`sdk_version: 5.49.1`, `python_version: 3.12`, `app_file: app.py`).
`requirements.txt` installs the Gradio UI plus the Transformers/`spaces` stack
used by Mode C. Pick the mode that matches where your models run:

### Mode C — in-process Transformers on ZeroGPU (no external endpoints)

Use this for a self-contained community demo on a ZeroGPU Space:

1. Create a Gradio Space and select **ZeroGPU** hardware (`zero-a10g`).
2. Keep the model repos public, or add an `HF_TOKEN` Space secret if they are
   private/gated. Public repos need no secret.
3. Optionally set Space variables:
   - `REX_TRI_BACKEND=local-models` (also auto-selected on ZeroGPU when no
     endpoint URLs are set)
   - `REX_TRI_CODER_MODEL`, `REX_TRI_REASONER_MODEL`, `REX_TRI_OUTPUT_MODEL`
     (default to the `Atinl99` merged repos below)
   - `REX_TRI_LOCAL_MAX_NEW_TOKENS=256` (lower than the 384 default to fit the
     free daily GPU quota more comfortably)
   - `REX_TRI_LOCAL_DEVICE=cuda` (optional on ZeroGPU; set explicitly to force
     CUDA placement during module init)
   - `REX_TRI_GPU_DURATION=60` (per-request `@spaces.GPU` budget in seconds)

`app.py` imports `spaces` before PyTorch, builds all three models on `cuda` at
module scope, and decorates the full multi-role route with `@spaces.GPU`. Expect
a slow first cold start while ~17 GB of weights download/pack. **Free-account
limits:** up to 2 ZeroGPU Spaces per account (the existing `Atinl99/rexintai`
pilot uses one slot) and 5 minutes/day of ZeroGPU GPU time per HF user, shared
across ZeroGPU Spaces. ZeroGPU is Gradio-only and requires a GPU-enabled Space
runtime; `REX_TRI_GPU_DURATION` sets the maximum function runtime used for
ZeroGPU scheduling and quota checks.

### Mode A — OpenAI-compatible endpoints (multi-host / higher scale)

Configure Space **variables**:

- `REX_TRI_BACKEND=openai`
- `REX_TRI_CODER_URL`, `REX_TRI_REASONER_URL`, `REX_TRI_OUTPUT_URL` (public HTTPS
  endpoints reachable from Hugging Face, e.g. your own GPU host or HF Inference
  Endpoints)
- optional `REX_TRI_CODER_MODEL`, `REX_TRI_REASONER_MODEL`,
  `REX_TRI_OUTPUT_MODEL` if server aliases differ

Configure Space **secrets**:

- `REX_TRI_API_KEY` (shared) or `REX_TRI_CODER_API_KEY` /
  `REX_TRI_REASONER_API_KEY` / `REX_TRI_OUTPUT_API_KEY`

On CPU-only hardware, remote endpoints are required because the local-models
mode has no GPU there.

### Mode B — Hugging Face Inference Providers

Configure secret `HF_TOKEN` and variables `REX_TRI_BACKEND=hf`,
`REX_TRI_CODER_MODEL`, `REX_TRI_REASONER_MODEL`, `REX_TRI_OUTPUT_MODEL`,
optionally `REX_TRI_HF_PROVIDER`.

> **Caveat:** HF Inference Providers only serve models that a provider hosts.
> Your custom merged repos (`YOUR_HF_ORG/qwen-coder-3b-hindi`, etc.) are **not**
> automatically served just because you uploaded them. Either deploy them to a
> supported endpoint/provider (Mode A), use Mode C on a GPU Space, or point the
> variables at base/supported models while your fine-tunes are pending hosting.

### Upload the Space

From `deliverables/rex_tri_model` after `hf auth login` (or set `HF_TOKEN` in
your local shell):

```python
from huggingface_hub import HfApi

api = HfApi()  # uses your logged-in token; never hardcode secrets here
space_id = "<hf-owner>/rex-tri-model"
api.create_repo(space_id, repo_type="space", space_sdk="gradio", exist_ok=True)
api.upload_folder(
    repo_id=space_id,
    repo_type="space",
    folder_path=".",
    ignore_patterns=[
        ".env", ".env.*", ".gitignore",
        "**/__pycache__/**", "**/*.pyc",
        "tests/**", "training/**", "kaggle/**", "datasets/**",
        ".github/**", "out/**", "outputs/**", "merged/**",
    ],
    commit_message="Deploy REX tri-model Space",
)
```

Then add the variables/secrets above in the Space settings (or with
`api.add_space_variable(...)` / `api.add_space_secret(...)`; keep secret values
out of code, logs and chat). Open the Space URL and test with a Hindi, Hinglish
and image example. `app.py` raises a UI error if a backend call or image input is
invalid and shows the full specialist trace in a collapsible panel.

### Publish to GitHub — `atinl99` authorised

This folder is also a standalone repository layout. Because the local checkout
sits inside the main RexINTAI repo, publish from a clean copy so you do not carry
the parent repo's unrelated work or accidentally commit secrets. The workspace
owner explicitly authorised using the existing `atinl99` GitHub account for this
deliverable; earlier drafts required a second account, which is no longer the
case. Do **not** create fake accounts.

```powershell
# 1. Copy only this deliverable into a fresh standalone repo (never copy out/)
$src = (Resolve-Path .\deliverables\rex_tri_model).Path
$dst = Join-Path $env:TEMP 'rex-tri-model-publish'
if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
Copy-Item -Recurse $src $dst
Set-Location $dst
git init -b main
git add .
git commit -m "REX tri-model v1 (Hindi/Hinglish)"

# 2. Create and push under the authorised atinl99 account
gh repo create atinl99/rex-tri-model --public --source . --push
# (or --private first if you want to review licences before publishing)
```

The repository is `.gitignore`-protected for `.env`, `out/`, adapters, merged
weights and caches. Never commit secrets, tokens, real `.env` files or model
weight shards; after pushing, verify `git ls-files` contains only source,
tests, docs and synthetic seed data. Review the AGPL and base-model licence
terms (Qwen Research License for Coder/Reasoner, Apache-2.0 for the actual
Qwen2.5-1.5B Output) before redistributing merged weights.

## 4. Kaggle training workflow (account with T4 quota)

Kaggle allows one account per real person — do not create fake accounts for
quota. The generator rejects `atinl99` by default; this workspace ran on the
existing `atinl99` Kaggle account with the explicit `--allow-existing-account`
opt-in and HF owner `Atinl99`. Only **two Kaggle GPU sessions may run
concurrently per account**, so the third training kernel must wait for one of
the first two to finish. Before pushing, make sure the Kaggle CLI is logged
into the intended account (`kaggle config view`).

### 4a. Prepare datasets

Create a **private Kaggle Dataset** with the slug `rex-tri-datasets` containing
`coder_seed.jsonl`, `reasoner_seed.jsonl`, `output_seed.jsonl`, and
`smoke_prompts.jsonl` from the `datasets/` folder (this workspace created
`atinl99/rex-tri-datasets`; the HF mirror is
<https://huggingface.co/datasets/Atinl99/rex-tri-datasets>). Replace the seeds
with reviewed Hindi/Hinglish data before judging quality; see
[`datasets/README.md`](datasets/README.md) for schema, alignment and data-quality
requirements. The generated training/eval `kernel-metadata.json` files attach
`<kaggle_username>/rex-tri-datasets` as a dataset source, so the dataset must
exist under that account/slug before you push the kernels (or edit
`dataset_sources` and `DATA` to point at your own attached dataset).

### 4b. Generate and push the kernels

```powershell
# Generic template (placeholder owners warn):
python kaggle/build_notebooks.py --kaggle-username <kaggle_account> --hf-org <hf_owner>

# Actual run in this workspace: existing atinl99 account, ungated Qwen2.5-1.5B
# output family, adapters kept in Kaggle output (no HF token inside Kaggle):
python kaggle/build_notebooks.py --kaggle-username atinl99 --hf-org Atinl99 `
  --output-family qwen-1.5b --allow-existing-account --skip-hub-push `
  --output-dir out/actual_kernels
python kaggle/build_eval_kernel.py --kaggle-username atinl99 --hf-org Atinl99 `
  --output-family qwen-1.5b --allow-existing-account --output-dir out/actual_eval

# Training kernels: GPU T4 required (4-bit QLoRA check refuses P100-class GPUs)
kaggle kernels push -p out/actual_kernels/rex-tri-coder-hi --accelerator NvidiaTeslaT4
kaggle kernels push -p out/actual_kernels/rex-tri-reasoner-hi --accelerator NvidiaTeslaT4
# Push the output kernel after one of the two GPU sessions above finishes:
kaggle kernels push -p out/actual_kernels/rex-tri-output-hi --accelerator NvidiaTeslaT4

# Download each finished kernel's output, then publish the adapter to the Hub:
kaggle kernels output <kaggle_account>/<remote-slug> -p out/dl-coder
python training/upload_adapter.py --role coder `
  --adapter-dir out/dl-coder/rex-coder-hi/adapter `
  --metrics out/dl-coder/rex-coder-hi/metrics.json `
  --run-config out/dl-coder/rex-coder-hi/run_config.json `
  --repo-id Atinl99/qwen-coder-3b-hindi-adapter

# After all three adapters are public on the HF Hub (GPU T4):
kaggle kernels push -p out/actual_eval/rex-tri-eval --accelerator NvidiaTeslaT4

# Merge / GGUF export kernels (CPU, no GPU quota; one kernel per role):
kaggle kernels push -p out/actual_kernels/rex-tri-merge-coder
kaggle kernels push -p out/actual_kernels/rex-tri-merge-reasoner
kaggle kernels push -p out/actual_kernels/rex-tri-merge-output
```

Training kernels always need GPU on and Internet on. With `--skip-hub-push`
(the actual run) `PUSH_ADAPTER_TO = None`, so no `HF_TOKEN` secret is needed
inside Kaggle: adapters stay in `/kaggle/working/<run>/adapter` and are uploaded
locally with `training/upload_adapter.py` using the local HF login. Without
`--skip-hub-push`, each training kernel expects a Kaggle secret named
`HF_TOKEN` and uploads the adapter to `<hf_org>/<adapter_suffix>`. Merge
kernels run on CPU with Internet on; with `--skip-hub-push` their merged
weights stay in `/kaggle/working/merged/<role>-merged/` for selective download
(sharded at 1 GB by `MAX_SHARD_SIZE`), otherwise they push to the Hub when
`HF_TOKEN` is present.
Check status with `kaggle kernels status <kernel>` or the Kaggle UI. The
committed `kaggle/kernels/` folders are templates with placeholder owners and
must be regenerated with your values before pushing. Re-run the builders
whenever `training/*.py`, `kaggle/build_notebooks.py`, or
`kaggle/build_eval_kernel.py` changes, because the scripts are embedded into
the notebooks.

What the kernels do:

- **Training notebooks:** install pinned ML deps, write `train_lora.py`, run
  QLoRA on the role dataset, save `adapter/`, `metrics.json` and `run_config.json`,
  then optionally upload the adapter to `<hf_org>/<adapter_suffix>` (configurable
  `PUSH_ADAPTER_TO`). The Reasoner is trained on text rows only in v1; its vision
  tower is not fine-tuned.
- **Eval notebook (`rex-tri-eval`):** installs the same pinned deps, writes
  `train_lora.py` + `evaluate_adapter.py`, loads each public adapter from the
  Hub, and runs `evaluate_adapter.py` on the held-out seed row plus the new
  `smoke_prompts.jsonl` prompts. It writes raw generations (`eval_<role>.json`)
  and descriptive counts (`summary.json`) — a generation/plumbing check, not a
  Hindi/Hinglish quality benchmark.
- **Merge notebooks (one per role):** pull the role adapter, merge it into its
  base checkpoint, write a model card with the inherited-licence note, shard
  merged weights at 1 GB (`--max-shard-size 1GB`), and for causal roles build
  `llama.cpp` in `/tmp` and
  convert to f16 GGUF then quantize to `Q4_K_M` (intermediate f16 GGUF deleted
  by default). They upload merged HF weights + Q4 GGUF and clean up the local
  copy when `PUSH_MERGED_TO_HUB`/`CLEANUP_AFTER_UPLOAD` are True, or keep the
  artifacts in kernel output when pushing is disabled. Vision Reasoner produces
  merged HF weights only; GGUF export there is not automated.

### 4c. Local GPU training alternative

```powershell
# Format/validation dry run (no GPU needed)
python training/train_lora.py --role coder --data datasets/coder_seed.jsonl --output out/coder --dry-run

# Real run on a T4-class CUDA GPU with a reviewed dataset
python training/train_lora.py --role coder --data <reviewed.jsonl> --output out/coder `
  --steps 400 --max-length 1024 --batch-size 1 --grad-accum 8

# Optional generation smoke check on the held-out row + new smoke prompts
python training/evaluate_adapter.py --role coder `
  --adapter <hf_or_local_adapter> --output out/eval_coder.json

# Publish adapter + metrics + honest model card to the Hub
python training/upload_adapter.py --role coder `
  --adapter-dir out/coder/adapter --metrics out/coder/metrics.json `
  --run-config out/coder/run_config.json `
  --repo-id <hf_org>/qwen-coder-3b-hindi-adapter

# Merge + GGUF + publish (output dir must be new/empty)
python training/merge_adapter.py --role coder `
  --adapter <hf_or_local_adapter> --output out/coder-merged `
  --llama-repo <path\to\llama.cpp> --quantize-bin <path\to\llama-quantize> `
  --quant Q4_K_M --push-to-hub <hf_org>/qwen-coder-3b-hindi
```

Training notes:

- QLoRA uses 4-bit NF4 (`bitsandbytes`), T4-class GPU required; you can pass
  `--model-id`, `--steps`, `--max-length`, etc. `120` steps in the notebook is a
  smoke-test value for the tiny seed data, not a recommended production schedule.
- The Output role base `meta-llama/Llama-3.2-3B-Instruct` is gated: accept the
  licence on Hugging Face and use a token with access. For an ungated fallback,
  run the builder with `--output-family qwen-1.5b` (used by the actual Kaggle
  run): it switches Output to `Qwen/Qwen2.5-1.5B-Instruct` (Apache-2.0) and repo
  suffix `qwen-output-15b-hindi*`. `Qwen/Qwen2.5-3B-Instruct` (Qwen Research
  Licence) is another causal drop-in with the same LoRA target module names.
- `train_lora.py` applies the same system prompt + per-language directive format
  as the runtime router; `output_seed.jsonl` rows also mirror the exact runtime
  specialist-notes wrapper to avoid training-serving skew.
- Vision processor note: `transformers==4.51.3`'s
  `ProcessorMixin.apply_chat_template(tokenize=True)` crashes on plain-string
  message content (Qwen2.5-VL). `train_lora.py`/`evaluate_adapter.py` therefore
  render with `tokenize=False` and tokenize with the processor's tokenizer; both
  paths are covered by unit tests.

## Model choices and licences

| Want | Role | Option | Licence | Notes |
|---|---|---|---|---|
| Default | Coder | `Qwen/Qwen2.5-Coder-3B-Instruct` | Qwen Research | Ungated, strong code; review licence before public/commercial use |
| Permissive | Coder | `Qwen/Qwen2.5-Coder-7B-Instruct` or `1.5B-Instruct` | Apache-2.0 | Drop-in via `--model-id` / config + repo names; 7B needs more VRAM/time |
| Default | Reasoner+Vision | `Qwen/Qwen2.5-VL-3B-Instruct` | Qwen Research | Ungated; Hindi/vision quality needs evaluation |
| Permissive | Reasoner+Vision | `Qwen/Qwen2.5-VL-7B-Instruct` | Apache-2.0 | Larger; validate T4 4-bit memory before relying on it |
| Alternative | Reasoner+Vision | `microsoft/Phi-3.5-vision-instruct` | MIT | Older; weaker Hindi; would need processor/model-class adaptation, not a drop-in |
| Default | Output | `meta-llama/Llama-3.2-3B-Instruct` | Llama 3.2 Community | Gated manual acceptance |
| Permissive (actual Kaggle run) | Output | `Qwen/Qwen2.5-1.5B-Instruct` | Apache-2.0 | Ungated; selected with `--output-family qwen-1.5b` (`qwen-output-15b-hindi*` repos) |
| Alternative | Output | `Qwen/Qwen2.5-3B-Instruct` | Qwen Research | Ungated; adjust notebook/model names |

Runtime `rex_tri/config.py` defaults to placeholder HF repos
(`YOUR_HF_ORG/...`). Override with `REX_TRI_<ROLE>_MODEL` or edit `config.py` to
your actual namespace.

## Configuration reference

| Variable | Used by | Meaning |
|---|---|---|
| `REX_TRI_BACKEND` | `app.py` | `openai`/`local`, `hf`/`huggingface`/`inference-providers`, or `local-models`/`transformers`/`zerogpu`. Unset auto-selects: endpoint URL → `openai`, else ZeroGPU → `local-models`, else `hf` |
| `REX_TRI_BASE_URL` | OpenAI backend | Shared base URL (include `/v1`) |
| `REX_TRI_<ROLE>_URL` | OpenAI backend | Per-role override (`CODER`, `REASONER`, `OUTPUT`) |
| `REX_TRI_<ROLE>_MODEL` | CLI `--backend hf`, app, OpenAI/local-models | Per-role model id / server alias / HF repo id |
| `REX_TRI_API_KEY` | OpenAI backend | Shared API key fallback |
| `REX_TRI_<ROLE>_API_KEY` | OpenAI backend | Per-role API key |
| `REX_TRI_HF_PROVIDER` | HF backend | Optional provider name passed to `InferenceClient` |
| `REX_TRI_LOCAL_MAX_NEW_TOKENS` | Local-models backend | Per-role generation cap (default 384; lower it to save ZeroGPU quota) |
| `REX_TRI_LOCAL_DEVICE` | Local-models backend | Target device; default `cuda` when available, else `cpu` |
| `REX_TRI_GPU_DURATION` | ZeroGPU app | `@spaces.GPU` duration budget in seconds (default 60) |
| `HF_TOKEN` | CLI `--backend hf`, private/gated Spaces, Kaggle secrets | HF token; keep as a secret, never paste into chat or files. Public model repos need no token in a Space |

## Licence

- **Original code and documentation in this folder** are part of the RexINTAI
  project and distributed under the **GNU Affero General Public License v3.0**
  (see [`LICENSE`](LICENSE)).
- **Base model weights and fine-tuned derivatives** are *not* covered by AGPL:
  they remain under their own licences (Qwen Research License for the default
  Qwen checkpoints; Llama 3.2 Community Licence for the gated Output base).
  Check and comply with the applicable model licence before publishing merged
  weights or running a public service.
- **Seed datasets** are synthetic examples for pipeline testing; replace them
  with reviewed data that you have the right to use and redistribute.

## Known limitations / next steps

1. **Smoke-trained adapters are not quality models yet.** The real T4 eval
   generated 5 non-empty completions per role, but the generations show wrong
   answers, repeated-token degeneration and incoherent final responses (see
   *Current verification status*). Train only after replacing seed data with
   reviewer-checked Hindi/Hinglish examples and a frozen role-specific
   evaluation set; then measure language compliance, executable code pass rate,
   math/logic accuracy, image grounding and latency before making quality
   claims or offering a production service.
2. **Reasoner vision LoRA** is text-only in v1. Add image-grounded training rows
   and evaluate Hindi OCR/chart/screenshot tasks separately.
3. **Heuristic router** can miss unusual phrasings; use `--task` overrides or
   evolve `plan_route` with tests. It is deterministic and testable, not a
   semantic classifier.
4. **Serving three models:** fine-tuned merged repos need either hosted
   OpenAI-compatible endpoints (Mode A), a GPU Space running the in-process
   Transformers backend (Mode C), or a provider that actually serves them; HF
   Inference Providers alone will not host custom weights automatically. Mode C
   holds all three models in memory on one GPU and is subject to ZeroGPU's
   free-account 2-Space limit, 5 min/day quota per user, cold-start download/pack
   time and ~17 GB weight footprint. No throughput/latency benchmark has been
   run yet.
5. **Community concurrency:** the Space queue uses
   `default_concurrency_limit=1` so one request is served at a time per Space
   replica. For heavier community traffic, scale the three backend endpoints
   (Mode A) and raise or remove the Space concurrency limit; the router itself
   is stateless per request.
6. **No live web/tool research:** v1 sends prompts only to the three models (no
   browser, search, calculator tool or citation retrieval). Add retrieval in front
   of the router and evaluate grounded answers if verifiable web research is
   required.
7. **Accounts/credentials:** this workspace uses the existing `atinl99` Kaggle
   account (explicit opt-in), `Atinl99` HF user, and the authorised `atinl99`
   GitHub account. No fake accounts or second accounts were created. The gated
   Llama Output base still requires user-side licence acceptance for the default
   template; the actual Kaggle run used ungated Qwen2.5-1.5B for Output.
