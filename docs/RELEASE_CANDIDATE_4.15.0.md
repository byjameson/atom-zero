# Atom Zero 4.15.0 release candidate (chat correction v27 stack)

Status: **candidate prepared locally; not published.** The latest public
release remains 4.14.0. This document lists what passed and what still blocks
cutting 4.15.0.

## Candidate contents

- Version target: **4.15.0** (pyproject/src still at 4.14.0 until the release
  checklist runs).
- Chat correction adapter: v27, SHA-256
  `d646c05db752753adaaac54fc2ef6c09b9fd4a26c8cd9d9e9a8da0bf769fea3f`.
- Staged HF folder: `tmp/hf_chat_correction_v27` (adapter files + card; ready
  for upload as `byjameson/atom-zero-1.5b-chat-correction-v27` if the release
  is approved).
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

## Remaining release checklist (not yet done)

1. Bump version to 4.15.0 in `pyproject.toml` and `src/atomzero/__init__.py`.
2. Run the release gate and record a combined `release_4_15_gate.json`.
3. Build wheel/sdist, clean-install smoke test, and verify packaged tools.
4. Resolve or explicitly scope the CI/full-suite blocker: the latest CI run
   was 53 failed / 8879 passed, mostly pre-existing research harness pins,
   worktrees and parser-version tests; product chat/tool tests pass. A release
   record must either show a green full suite or state the exact product-only
   verification scope.
5. Publish targets if approved: GitHub release `v4.15.0`, PyPI `atomzero
   4.15.0`, Hugging Face and ModelScope adapter cards, project site, and
   social posts. Tokens available locally: GitHub, PyPI, Hugging Face,
   ModelScope.
6. Update `docs/ATOMZERO_2027_GIFT_FINDINGS.md` and the release record with
   final URLs and verification.

## Claim boundary

Narrow chat correction on frozen holdout24/25/18 with the product safety
layers, plus the unchanged 4.14.0 eight exact-skill tools. No general chat,
general safety, architecture, scale, Terminal-Bench, ASI or RSI claim. Raw
adapters remain unsafe without the safety layer.
