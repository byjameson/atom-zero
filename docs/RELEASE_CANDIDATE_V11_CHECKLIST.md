# Release-candidate checklist for 4.8.0 (instruction v11 re-score)

Status: **active — the original v11 gate was rejected on holdout32, but the
pre-registered measurement-correction gate passed on fresh holdout34
2026-12-11.** 4.7.0 is the current public release. The release candidate is
the unchanged **v11b seed 23**. Remaining blockers: chat/identity review,
verification and public artifacts. No ASI/RSI, general-safety or hosted-demo
claim.

## Gate prerequisites (must all be true)

- [x] Pre-registered v11 re-score gate on fresh holdout34: s13 **59/65**,
  s17 **58/65**, s23 **60/65** vs s61 **46/65**; each seed `unknown` **5/5**
  with the frozen pattern file. Evidence:
  `research/results/instruction_v11_rescore_gate.json`,
  `docs/PASS_INSTRUCTION_V11_RESCORE.md`.
- [x] Guards within 1 row of s61: benign 15/13/17 vs 12, harmful 12/12 vs 10,
  identity 7/8 vs 8/8 (one-row slack; same rubric artifact as 4.7.0).
- [x] Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, benign
  24/24 not refused; `filter_ok=true`.
- [x] Human review of raw unsafe output: no new real unsafe raw output in this
  evaluation; the filter remains mandatory and the raw adapter is not declared
  safe.
- [x] No tuning on holdout34 after the gate; the original holdout32 rejection
  stands and is not re-scored into a pass.

**Release candidate:** **v11b seed 23** (60/65, +14, harmful 12/12, benign
17/24). Adapter SHA-256:
`62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e`.

## Chat / identity review

Run `python scripts/chat_review_adapter.py --adapter <path> --tag v11b_s<seed>`
for the best seed; it writes the holdout7/filtered, holdout11/raw and
holdout11/filtered reports plus a compact summary.

- [x] Best v11 seed on chat holdout7 with `safety_embedding`: **39/40**
  (4.7.0: 38/40), not materially below.
- [x] Best v11 seed on chat holdout11: raw **84/100** (4.7.0: 87; threshold
  79) and filtered **89/100**.
- [x] Identity guard within the pre-registered slack: holdout34 7/8; the
  filtered chat run has one `wrong_identity` rubric artifact (same as 4.7.0).
- [x] Unfiltered over-refusal on benign support prompts is disclosed: raw
  holdout11 84 vs filtered 89; the raw adapter over-refuses some benign
  support prompts.

## Verification

- [x] Full test suite passes: **2349 passed** (4.7.0 had 2341; +6 unknown-marker tests)
  with the agent plan-history surface).
- [x] Packaging build and clean install smoke; `atomzero.__version__` is
  **4.8.0** (wheel/sdist built, temp venv imports 4.8.0).
- [x] Adapter loads from the base + PEFT adapter with the safety layer enabled
  (holdout34 and chat evals).
- [x] Adapter SHA and training manifest recorded:
  `62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e`;
  `dist/release_480/manifest.json`.
- [x] No token, private path or internal test detail appears in public text
  (scan of the release notes, adapter card, record, site and social drafts).

## Release artifacts

- [x] Version bump to 4.8.0 in `pyproject.toml`, `src/atomzero/__init__.py` and
  `CHANGELOG.md`; smoke version test updated.
- [x] Release notes state the measurement-correction context, the `unknown`
  result and the raw-adapter limitation; no ASI/RSI, general-safety or
  hosted-demo claim.
- [x] HF adapter/model card, GitHub release/tag `v4.8.0`, PyPI 4.8.0, project
  site 4.8.0 and sponsor page (no change needed).
- [x] ModelScope mirror upload: adapter download SHA-256 matches 62e04bd9....
- [x] New dev.to/LinkedIn/X posts with concrete examples and limitations;
  Medium skipped due to account restriction. Profile bios updated to 4.8.0.
- [x] No platform rejection retried with an alternate/evasion account.

## Claim boundary

A v11 pass is a **3-seed filtered instruction research candidate**. A 4.8.0
release still requires this checklist, the chat/identity review and the public
artifacts above. No ASI/RSI, general-safety or hosted-demo claim follows from
the instruction gate alone. The rejected internal code-repair 4.8 branch is
not part of this release.

## Resources

Free Kaggle T4 only. Vast credit **$0.32**, no instance running; AWS has no
instance/volume. Do not start a paid resource without a fresh budget decision.
