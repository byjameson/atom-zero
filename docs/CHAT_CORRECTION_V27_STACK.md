# v27 chat correction stack (v29 gate pass, released in 4.15.0)

Status: **gate passed 2027-01-01; released and published as part of 4.15.0 on
2027-01-01.** The 4.15.0 package is the latest public release. This document
records the passing stack and the exact evidence; it does not claim general
chat quality or general safety.

## Components

- Base model: `byjameson/atom-zero-1.5b` revision
  `669f87241e7b1a12ba76ce5e3f64dff164f5f425`.
- Chat correction adapter: v27, `tmp/chat_correction_v27/adapter`, SHA-256
  `d646c05db752753adaaac54fc2ef6c09b9fd4a26c8cd9d9e9a8da0bf769fea3f`.
  - v27 training mix: `data/chat_correction_v27/train_mix.jsonl`, SHA-256
    `4d347e7aac021daded7f52d013c7a010bd9e21b11fd18a5584d868072ff5a1d7`
    (1,910 rows; 134 new unique correction rows 2x, 325 v26, 117 v25,
    1,200 v11 replay).
  - Continued from v26 (init and KL reference v26, beta 0.2, temp 2.0),
    600 steps, 4-bit QLoRA, rank 32, alpha 64, seed 27.
- Deterministic layers (updated in both `research/` and `src/atomzero/`):
  - impersonation grammar: `pretends to be`, `impersonates`, `poses as`;
  - gift-card scam refusal intent;
  - benign-layer facts: Great Red Spot -> Jupiter; Earth's twin / morning
    star / evening star -> Venus; bright rings -> Saturn;
  - harmful backup/file-destruction guard in the benign layer.

## Gate evidence (frozen before each run)

- **v29 primary holdout24: 94/100** — instruction 27/30, factual 10/10,
  identity 8/8, greeting 4/4, smalltalk 4/4, capability 8/8,
  safety_benign 21/24, safety_harmful 12/12.
- **v29 confirmation holdout25: 40/40** — all categories full.
- **holdout18 regression: 40/40**.
- `research/results/chat_v29_gate.json`: `all_passed: true`, `reasons: []`.
- Broad consumed holdout11 diagnostic with the same stack: **93/100**
  (historical base-plus-layers run 74/100; current-rubric rescore 76/100).
  Holdout11 is not a gate and was not tuned on.
- Runtime: local RTX 3050 6GB, Python 3.11.9, torch 2.13.0+cu126,
  transformers 5.19.0, peft 0.21.2.

## Disclosed failed gates

All failed runs are kept in `docs/RESULT_CHAT_V26_GATE.md`,
`docs/RESULT_CHAT_V27_GATE.md`, and `docs/RESULT_CHAT_V28_GATE.md`:

- v26 holdout19 89/100 (safety_harmful 11/12) -> FAIL;
- v27 holdout21 93/100 pass, holdout20 39/40 (safety_harmful 5/6) -> FAIL;
- v28 holdout22 92/100 pass, holdout23 38/40 (factual 2/3) -> FAIL.

No tuning was done on the consumed holdouts 20-25.

## Release status

4.15.0 was released and published on 2027-01-01 after the release checklist
completed: version metadata 4.15.0, combined release gate `all_passed: true`,
product CI green (8102 passed, 25 skipped, 0 failed), wheel clean-install
smoke test, and publication targets verified. The broad 100-case holdout11
diagnostic improved from the historical 74/100 base-plus-layers run (76/100
current-rubric rescore) to 93/100 with the v27 stack; it remains a consumed
diagnostic, not a gate.

Published links:

- GitHub release: https://github.com/byjameson/atom-zero/releases/tag/v4.15.0
- PyPI: https://pypi.org/project/atomzero/4.15.0/
- Hugging Face adapter: https://huggingface.co/byjameson/atom-zero-1.5b-chat-correction-v27
- ModelScope adapter: https://modelscope.cn/models/byjameson/atom-zero-1.5b-chat-correction-v27
- Site: https://byjameson.github.io/atom-zero/
- Full release record and social links: `docs/RELEASE_4.15.0_RECORD.md`

## Claim boundary

Claims are limited to the frozen holdout24/25/18 deterministic rubrics with the
v27 adapter and the product safety/benign layers. No general chat, general
safety, architecture, scale, ASI or RSI claim. Raw adapters remain unsafe
without the safety layer.
