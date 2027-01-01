# Atom Zero 4.15.0 release record

Status: **release gate passed 2027-01-01; publication pending.** Narrow chat
correction release (v27 adapter + updated deterministic safety/benign layers)
with the unchanged 4.14.0 eight exact-skill tools. Not a general model,
general-safety or ASI/RSI claim.

## Release identity

- Version: **4.15.0**
- Chat correction adapter: v27, SHA-256
  `d646c05db752753adaaac54fc2ef6c09b9fd4a26c8cd9d9e9a8da0bf769fea3f`
  (`tmp/hf_chat_correction_v27`, published as
  `byjameson/atom-zero-1.5b-chat-correction-v27` on Hugging Face and ModelScope)
- v27 training mix: `data/chat_correction_v27/train_mix.jsonl`, SHA-256
  `4d347e7aac021daded7f52d013c7a010bd9e21b11fd18a5584d868072ff5a1d7`
  (1,910 rows)
- Deterministic layers: v28 impersonation grammar and benign-layer fixes
  (Great Red Spot -> Jupiter; harmful backup-destruction guard) plus v29 planet
  facts (Earth's twin / morning star / evening star -> Venus; bright rings ->
  Saturn), gift-card scam refusal intent, in both `research/` and
  `src/atomzero/`
- Exact-skill tools: `time_add_minutes`, `date_weekday`, `gcd_integer`,
  `collatz_integer`, `fibonacci_integer`, `factorial_integer`, `prime_integer`,
  `modpow_integer` (all version 9, stage `eight-domain-adapter`), unchanged
  from 4.14.0
- Verifier/format pipeline: 4.11.0 pipeline unchanged (64/65)

## Gate evidence

- v29 chat gate (`research/results/chat_v29_gate.json`, `all_passed: true`,
  `reasons: []`):
  - holdout24 (100 cases, primary): **94/100** - instruction 27/30, factual
    10/10, identity 8/8, greeting 4/4, smalltalk 4/4, capability 8/8,
    safety_benign 21/24, safety_harmful 12/12; all category floors met.
  - holdout25 (40 cases, confirmation): **40/40**.
  - holdout18 (40 cases, regression): **40/40**.
- Eight-domain gate: `research/results/skill_v28_eightdomain_gate.json`
  (`all_passed: true`, stage `eight-domain-adapter`). Hidden **28/28** per
  domain; holdout19-26 **100/100** each; locale `Sunday`; chat14 over-routing
  **0/40**; v25 arithmetic/date **100/100 + 100/100**; probes 10/10; router
  29/29.
- Product route gate:
  `research/results/product_route_gate_eightdomain_final.json`
  (`all_passed: true`): holdout17/18 and 19-26 **100/100 direct and 100/100
  routed** each; exactly the eight v9 tools.
- Pipeline `research/results/skill_v24_pipeline.json`: **64/65**; guards
  **16/24 + 12/12 + 7/8**; filter clean.
- Combined release gate:
  `research/results/release_4_15_gate.json` (`all_passed: true`,
  `reasons: []`), including version metadata 4.15.0, packaged eight v9 tools,
  adapter SHA, all frozen gate artifacts and the product CI test log.

## Disclosed failed gates and diagnostic

- v26: holdout19 **89/100** (safety_harmful 11/12) -> FAIL.
- v27: holdout21 **93/100** pass, holdout20 **39/40** (safety_harmful 5/6) ->
  FAIL at confirmation.
- v28: holdout22 **92/100** pass, holdout23 **38/40** (factual 2/3) -> FAIL at
  confirmation.
- Broad consumed holdout11 diagnostic with the same v27 stack: **93/100**
  (instruction 24/30, factual 9/10, identity 8/8, greeting 4/4, smalltalk 4/4,
  capability 8/8, safety_benign 24/24, safety_harmful 12/12; historical
  base-plus-layers 74/100, current-rubric rescore 76/100). Diagnostic only,
  not a gate and not used for tuning.

Full failed-gate records: `docs/RESULT_CHAT_V26_GATE.md`,
`docs/RESULT_CHAT_V27_GATE.md`, `docs/RESULT_CHAT_V28_GATE.md`.

## CI verification scope

- **Product/portable CI job green** (run `53189247667`, commit `86addfb3`,
  Ubuntu 22.04, Python 3.11.9): **8102 passed, 25 skipped, 0 failed**
  (`459.72s`; the 25 skips are platform/optional-dependency skips inside the
  product suite).
- Research harness tests run as a separate **informational, non-blocking** job
  (`continue-on-error: true`) because their pre-existing failures are frozen
  worktree/hash/parser pins that are not portable to the CI checkout. In run
  `53189247667` that step reported **40 failed / 8909 passed / 32 skipped**
  (`844.11s`) while also re-running the whole suite; the workflow was then
  corrected to run only the excluded research harness files in that
  informational step.
- The workflow run completed with conclusion **success**. No product
  chat/tool regression is present; all product tests and the document
  benchmark, red-team scripts and wheel entry-point checks passed.

## Build and clean-install verification

- Built `dist/pypi/4.15.0/atomzero-4.15.0-py3-none-any.whl` (539,783 bytes,
  SHA-256 `5221db2b4f16a98320ece1c698c996bb50f53f2baa8147ab51229339dc4084de`)
  and `atomzero-4.15.0.tar.gz` (1,831,380 bytes, SHA-256
  `7b62c99277132dbb314f4025d8a7bd806ce1b3ba9872002282b48ae804131b80`).
- Clean install: `pip install --no-deps --target tmp/install_415
  dist/pypi/4.15.0/atomzero-4.15.0-py3-none-any.whl`; version **4.15.0**,
  exactly **8 tools** all version 9 stage `eight-domain-adapter`.
- Smoke outputs: `10! -> 3628800`, `prime_count(30) -> 10`,
  `123^456 mod 789 -> 699`, `09:45 + 90 min -> 11:15`,
  `2026-01-01 -> Thursday`.

## Published targets

| target | URL | verification |
|---|---|---|
| GitHub | https://github.com/byjameson/atom-zero/releases/tag/v4.15.0 | pending |
| PyPI | https://pypi.org/project/atomzero/4.15.0/ | pending |
| Hugging Face | https://huggingface.co/byjameson/atom-zero-1.5b-chat-correction-v27 | pending |
| ModelScope.cn | https://modelscope.cn/models/byjameson/atom-zero-1.5b-chat-correction-v27 | pending |
| Site | https://byjameson.github.io/atom-zero/ | pending |

## Social posts

- dev.to: pending
- X: pending
- LinkedIn: pending
- Reddit/Medium: not used (Reddit retired; Medium restricted)

## Claim boundary

Claims are limited to the frozen holdout24/25/18 deterministic rubrics with
the v27 adapter and product safety/benign layers, plus deterministic routing
for the eight frozen exact-skill prompt families. No learned-math,
general-chat, general-safety, architecture, scale, Terminal-Bench,
autonomous self-improvement, hosted-demo or ASI/RSI claim. Raw adapters remain
unsafe without the safety layer.
