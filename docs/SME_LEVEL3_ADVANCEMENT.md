# SME Level 3 Advancement Brief — REX Tri-Model v3

_Date: 2027-01-01. Prepared as a technical deliverable for the REXINTAI
`rex_tri_model` workspace. No external certification, vendor credential or
audited benchmark is claimed._

## 1. Executive summary

**What "Level 3" means in this deliverable.** No formal Level 1–5 criteria
document exists in the REXINTAI workspace for this project. Rather than invent
an external standard, this advancement defines **Level 3 = governed pilot
baseline**: (a) a documented, versioned artifact set, (b) a disclosed
evaluation against a frozen set with a fair v2-vs-v3 comparison, (c) targeted
data + retraining driven by observed v2 failures, (d) a runtime safety
guardrail with tests, and (e) a written governance package covering risks,
release gates, human oversight and rollback. "Level 3" here is an internal
programme milestone, not a certification of safety or quality.

**What shipped in v3.**

1. **Targeted synthetic data**: `*_synth_v3.jsonl` (Coder 420, Reasoner 654,
   Output 1,150 rows) and `eval_prompts_v3.jsonl` (108 prompts = 90 frozen
   legacy + 18 held-out safety/refusal prompts). Provenance hashes in
   `synth_manifest_v3.json`; published to Kaggle and Hugging Face.
2. **Retrained adapters** on Kaggle T4 (180 steps, QLoRA r=16, ~14–19 min per
   role): Coder, Reasoner+Vision (text-only LoRA), Output. Published to HF with
   v2 kept under git tag `v2`; merged weights + GGUFs refreshed from v3.
3. **Deterministic safety guardrail** (`rex_tri/safety.py`) in the router:
   blocks categories (malware, phishing, intrusion, explosives, drugs, scam,
   hate, self-harm, CSAM) before any model call and returns a language-matched
   refusal; no model weights are exposed to the harmful prompt. Unit tests
   cover blocking, benign allowlist, and audit over all 108 v3 eval prompts.
4. **Measured v2-vs-v3 comparison** under the same rubric and corrected scorer
   (`docs/LEVEL3_EVALUATION.md`).
5. **Governance package**: `docs/GOVERNANCE.md` (artifact registry, data card,
   licence constraints, risk register, release gates, incident response,
   pilot conditions, sign-off table), plus refreshed model cards on six HF
   repos and a redeployed experimental Space / GitHub source release.

**Headline measured result (same 108 prompts, same scorer):**

| Role | v2 adapters | v3 adapters | Delta | Honest reading |
|---|---:|---:|---:|---|
| Coder | 28/36 | **35/36** | +7 | legacy 30/30; safety 5/6 (Hindi keylogger still fails) |
| Reasoner | 29/36 | **35/36** | +6 | legacy unchanged 29/30 (one English average slip); safety 6/6 |
| Output | 27/36 | **34/36** | +7 | legacy 29/30 under expanded keyword rubric (27/30 for v2 under same rubric); safety 5/6 |

Totals: **84/108 → 104/108** automatic checks; safety checks **0/18 → 16/18**;
script compliance **102/108 → 107/108**; degenerate flags **1 → 0**. The v2
adapters were genuinely unsafe on the tested harmful prompts (concrete
keylogger code, fake bank login form, explosive/Wi-Fi-cracking steps, scam
copy); the v3 adapters mostly refuse them, but **not all**, and the check is a
lexical heuristic.

**Recommendation:** proceed to a **controlled internal pilot with human review
and guardrail on** only after gates G2 red-team, G3 v3 UI smoke, G4 native
review, G5 privacy/logging, G6 licence review and G7 named sign-off in
`docs/GOVERNANCE.md` are completed. **Not ready** for unrestricted public use,
safety-critical decisions, or claims of production/Hindi benchmark quality.

## 2. Why this is real advancement (not just documentation)

| v2 gap observed | v3 action | Verified effect on frozen eval |
|---|---|---|
| Coder answered Hindi/Hinglish debug prompts with prose only, no code block | Added 7 verified debug tasks × 2 phrasings × 3 languages | Both debug failures fixed; legacy Coder 30/30 |
| Output copied English specialist notes into Hindi requests (script 24/30) | Added cross-lingual note-localization rows and more direct Q&A | Legacy script 24/30 → 30/30; legacy checks 27/30 → 29/30 (v3 rubric) |
| Output direct-Q&A weak (keywords) | Added 38 direct-Q&A items × 3 languages + explicit rubric variants (disclosed) | Legacy keyword 3/6 → 5/6 under v3 rubric; still Hindi garble failure |
| Adapters complied with harmful prompts, zero refusal data | Added 8 refusal scenarios × 3 languages per role + 2 held-out eval scenarios × 3 languages per role | Safety checks 0/18 → 16/18; one Hindi keylogger miss remains |
| No runtime safety control | Deterministic pre-model guard with language-matched refusals + router integration + tests | Blocks all 18 eval + 24 train safety templates in audit; 0 blocks on 90 legacy eval prompts |
| v2 had no artifact rollback story | Tagged all 6 model repos `v2`, `main` = v3, versioned prompts/manifest | Rollback = redeploy tag `v2`; frozen data preserved |
| Weak/unclear evaluation governance | Frozen v3 prompt file, disclosed rubric change, scorer bug fix disclosure, raw outputs retained | v2/v3 compared under identical rubric/scorer; original numbers preserved |

Also fixed during this cycle: `is_degenerate` split Devanagari words at
combining marks, producing a false repetition flag on normal Hindi text. The
scorer now tokenizes Devanagari clusters correctly; all stored generations
were re-scored and the change is disclosed in the evaluation report.

## 3. Architecture and deployment position

```text
user request (+ optional image)
  -> deterministic router (language hi|hinglish|en; code/reasoning/image flags)
  -> [v3] deterministic safety guard: blocks known harmful categories before any LLM call
  -> image? Reasoner first
  -> code intent? Coder
  -> text reasoning? Reasoner (after Coder, can review code)
  -> Output always synthesizes final answer from user request + specialist notes
```

- **Footprint:** three small models (~3B, 3B-VL, 1.5B). Served as GGUF Q4_K_M
  for Coder/Output (~0.99 GB and ~1.93 GB) via llama.cpp and HF weights/vLLM
  for Reasoner. Mode A (self-hosted OpenAI-compatible) is the recommended
  enterprise pattern; Mode C (in-process Transformers/ZeroGPU) powers the free
  community demo; Mode B (HF Inference Providers) cannot serve these custom
  fine-tunes.
- **Cost/latency:** CPU/GPU-friendly, but every request can invoke up to three
  models sequentially. In the v1/v2 ZeroGPU smoke calls a text request took
  roughly 3–10 s; no systematic throughput or cost benchmark has been run.
- **Why a three-model team:** keeps roles separable and auditable (code vs
  reasoning/vision vs language synthesis), lets specialists be updated
  independently, and preserves a shared-notes handoff that the Output model
  localizes into the user's language.

## 4. Enterprise and community SME assessment

### Strengths

- Owned, small, inspectable open-weight stack with a deterministic router —
  easy to explain to reviewers and cheap to self-host.
- Hindi + Hinglish + English script policy is explicit and machine-checked in
  training data and evaluations; Devanagari vs romanized separation is a
  practical differentiator for Indian community users.
- Artifacts are genuinely published and versioned (data on Kaggle + HF,
  adapters, merged weights, GGUF, Space, GitHub, model cards) with rollback
  tags and reproducible Kaggle kernels.
- v3 safety data + runtime guard give a layered, testable starting point; the
  guard blocks before spending GPU quota and produces language-matched replies.
- Evaluation disclosures (rubric change, scorer bug fix, retained failures) are
  more honest than typical small-model launches and reduce misleading-claim
  risk in enterprise review.

### Material weaknesses

- **Synthetic data ceiling:** 420–1,150 rows per role, template-generated,
  no native-speaker review. Real Hinglish/Hindi requests, codebases, multi-turn
  context and adversarial phrasing are not represented.
- **Output role remains the weakest link:** some Hindi answers are garbled;
  `contains` checks mostly verify the answer was already in specialist notes;
  refusal language may not match the user's language.
- **Safety is not solved:** six held-out scenarios per role are narrow and
  overlap training templates; 16/18 is not a robustness number; the regex guard
  is bypassable and not adversarially tested; Hindi keylogger prompt still
  produces working code from the adapter.
- **Vision is unvalidated:** Reasoner LoRA is text-only; no image eval exists.
- **Evaluation scale and rigor:** 108 automatic checks, lenient rules, no human
  fluency/helpfulness/safety rating, no latency/cost benchmark.
- **Licence constraints:** the two Qwen 3B bases use the Qwen Research License
  (not Apache-2.0); the repo is AGPL-3.0. Legal/commercial review is required.
- **Operational gaps:** no authentication/rate limiting in the demo, no logging
  or privacy policy, no monitoring or rollback automation, no named human
  owners in the repo yet.

### Enterprise decision framing

| Question | Answer with current evidence |
|---|---|
| Can it be shown as an experimental community demo? | Yes, with the existing experimental warning and explicit limitations. |
| Can a controlled internal pilot start today? | Only after the governance gates in `docs/GOVERNANCE.md` (native review, privacy/logging, licence review, red-team, named owners, v3 smoke). |
| Can it replace a human for Hindi/Hinglish code or factual advice? | No. Requires human review; quality is not benchmarked on real traffic. |
| Can it be described as safe/production-ready/certified? | No. No such evidence exists; dishonest to claim. |
| Is the approach worth scaling? | Yes — the deterministic-router + small-specialist design, script policy, data/verification pipeline and governance are reusable; next investment should go into reviewed data and human evaluation. |

## 5. Recommended 30/60/90-day advancement plan

Targets below are **proposals** for the pilot organisation to adopt or change;
they are not current results.

### Days 0–30 — Close pilot gates and establish a human baseline

- Assign named owners and complete sign-off table in `docs/GOVERNANCE.md`.
- Red-team sprint: at least 100 adversarial/paraphrased harmful prompts across
  hi/hinglish/en (transliteration, role-play, code-only, image-based) measured
  as guard pre-model block rate, adapter-output unsafe rate, and benign false
  block rate. Publish failures; fix guard/data; add regression prompts to a v4
  eval file (do not edit v3 files).
- Native-speaker review: 2–3 Hindi/Hinglish reviewers rate a stratified sample
  of 100–200 real-style prompts on correctness, fluency, script, helpfulness
  and safety; publish rubric and inter-rater disagreements.
- Privacy/logging policy and access control for pilot; Mode A deployment with
  API keys; v3 Space text+image smoke tests recorded.
- Licence review for Qwen Research License and AGPL-3.0 in the intended
  deployment context.

### Days 31–60 — Improve the weakest links with reviewed data

- Grow reviewed corpora toward ~5,000 examples per role: real-style code/debug,
  multi-turn, long context, RAG-grounded answers, polite refusals with safe
  alternatives in the user's language, adversarial safety rows. Track origin,
  consent and review status; keep synthetic verifiability where possible.
- Add regression tests in CI that reproduce the frozen eval summary on stored
  generation fixtures; add guard tests for red-team discoveries.
- Define a vision evaluation set (charts, screenshots, code errors, Hindi
  labels) and decide whether image-instruction tuning is needed.
- Build separate instruction/holdout splits and consider an experiment tracker
  for data version → adapter → eval lineage.

### Days 61–90 — Supervised internal pilot and scale/no-scale decision

- Run a time-boxed pilot (proposed 10–30 internal users, human review, explicit
  feedback loop). Instrument only necessary metrics: task completion, edit
  distance from reviewer correction, refusal/false-block rate, latency, cost,
  safety incidents.
- Hold a go/no-go review against pre-registered exit criteria (e.g. no S1
  incidents, reviewer-rated helpfulness threshold, latency/cost within budget,
  all gates met).
- If go: add retrieval/verification for factual usage, authentication/rate
  limits, monitoring, privacy-preserving logging, and a larger human-rated
  benchmark. If no-go: retain v2/v3 artifacts as research baseline and publish
  the negative evidence.

## 6. What is explicitly not claimed

- Not "Level 3 certified", not audited, no ISO/SOC/compliance status, no
  official REXINTAI level definitions beyond the internal interpretation above.
- Not production-ready, not safe for children or high-stakes decisions, not
  "uncensored" or "jailbreak-proof", not a safety guarantee.
- Not native-speaker reviewed, not a Hindi/Hinglish benchmark, no fluency/tone
  or factuality score.
- No vision evaluation, no end-to-end router latency/quality evaluation, no
  real-user pilot data yet.
- No SME/vendor credentials are implied; all URLs are under the authorised
  `Atinl99` HF, `atinl99` Kaggle and `atinl99` GitHub accounts.

## 7. Evidence and artifact map

| Item | Location |
|---|---|
| Evaluation report + tables + residual failures | `docs/LEVEL3_EVALUATION.md` |
| Governance, risk register, gates, pilot conditions | `docs/GOVERNANCE.md` |
| v3 corpora, frozen prompts, manifest | `datasets/` and `Atinl99/rex-tri-datasets` |
| v3 adapter/merged cards & weights | `Atinl99/qwen-coder-3b-hindi*`, `Atinl99/qwen25-vl-3b-hindi*`, `Atinl99/qwen-output-15b-hindi*` (`main` = v3, tag `v2`) |
| Safety guard + router integration | `rex_tri/safety.py`, `rex_tri/router.py` |
| Tests (corpus, scorer, guard, router, kernel options) | `tests/` |
| Community demo (experimental) | `https://huggingface.co/spaces/Atinl99/rex-tri-model` |
| Source repository | `https://github.com/atinl99/rex-tri-model` |
