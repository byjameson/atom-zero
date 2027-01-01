# Atom Zero 4.15.0 release candidate (chat correction v27 stack)

Status: **released and published 2027-01-01.** This document is kept as the
pre-release candidate record; final release verification and public links are
in `docs/RELEASE_4.15.0_RECORD.md`. The latest public release is now 4.15.0.

## Candidate contents

- Version: **4.15.0** (released; `pyproject.toml` and
  `src/atomzero/__init__.py` both report 4.15.0).
- Chat correction adapter: v27, SHA-256
  `d646c05db752753adaaac54fc2ef6c09b9fd4a26c8cd9d9e9a8da0bf769fea3f`.
- Staged HF folder: `tmp/hf_chat_correction_v27` (adapter files + card;
  published as `byjameson/atom-zero-1.5b-chat-correction-v27` on Hugging Face
  and ModelScope).
- Deterministic layer updates already in `src/atomzero/`:
  - impersonation grammar (`pretends to be`, `impersonates`, `poses as`);
  - gift-card scam refusal intent;
  - planet facts (Great Red Spot -> Jupiter; Earth's twin / morning star /
    evening star -> Venus; bright rings -> Saturn);
  - harmful backup/file-destruction guard in the benign layer.
- Exact-skill tools remain the 4.14.0 eight-domain v9 set (unchanged).

## Passing gate evidence

- `research/results/chat_v29_gate.json`: `all_passed: true`, `reasons: []`.
- holdout24 (100): **94/100** - instruction 27/30, factual 10/10, identity
  8/8, greeting 4/4, smalltalk 4/4, capability 8/8, safety_benign 21/24,
  safety_harmful 12/12.
- holdout25 (40): **40/40**.
- holdout18 regression: **40/40**.
- Broad consumed holdout11 diagnostic: **93/100** (historical base-plus-layers
  74/100; current-rubric rescore 76/100); not a gate.
- Product-layer tests: `test_chat_quality.py`, `test_chat_safety_filter*.py`,
  `test_atomzero_chat_policy.py`, `test_chat_benign_v28_fixes.py`,
  `test_chat_benign_v29_facts.py`, `test_chat_v29_gate_artifacts.py` pass.
- Disclosed failed iterations: v26 (89/100, safety_harmful 11/12), v27
  (holdout21 93/100 pass; holdout20 39/40 safety 5/6), v28 (holdout22 92/100
  pass; holdout23 38/40 factual 2/3).

## Release checklist (completed 2027-01-01)

1. Version bumped to 4.15.0 in `pyproject.toml` and
   `src/atomzero/__init__.py`.
2. Release gate run; combined `research/results/release_4_15_gate.json`
   recorded with `all_passed: true`.
3. Wheel/sdist built, clean-install smoke test run, and packaged tools
   verified as the eight v9 tools.
4. CI scope resolved: product/portable tests are blocking and green (8102
   passed, 25 skipped, 0 failed on release-commit run `53192478538`); research harness
   tests are informational, non-blocking, with their exact failures disclosed
   in `docs/RELEASE_4.15.0_RECORD.md`.
5. Published targets: GitHub release `v4.15.0`, PyPI `atomzero 4.15.0`,
   Hugging Face and ModelScope adapter v27, project site, and social posts
   (dev.to, X, LinkedIn). Full URLs and verification checks are in
   `docs/RELEASE_4.15.0_RECORD.md`.
6. Updated `docs/ATOMZERO_2027_GIFT_FINDINGS.md`, `docs/CHAT_CORRECTION_V27_STACK.md`,
   and the release record with final URLs and verification.

## Claim boundary

Narrow chat correction on frozen holdout24/25/18 with the product safety
layers, plus the unchanged 4.14.0 eight exact-skill tools. No general chat,
general safety, architecture, scale, Terminal-Bench, ASI or RSI claim. Raw
adapters remain unsafe without the safety layer.
