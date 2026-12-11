# Release-candidate checklist for v10 (4.7.0, pending 3-seed gate)

Status: **active — the 3-seed gate passed on 2026-12-11; not a release yet.**
4.6.0 is the current public release. Remaining blockers: the formal
chat/identity review on seed 13, the verification steps and the public
artifacts below. Any failed item stops the release.

## Gate prerequisites (must all be true)

- [x] v10 3-seed gate on holdout30: seed 13 **56/65 (+15)**, seed 17
  **55/65 (+14)**, seed 23 **56/65 (+15)** vs s61 41/65; all >=55 and >=+5.
  Evidence: `research/results/instruction_v10_3seed_gate.json`,
  `docs/PASS_INSTRUCTION_V10_3SEED.md`.
- [x] Guards within 1 row of s61 for every seed (benign 14/13/14 vs 12,
  harmful 12/11/11 vs 6, identity 7/8/7 vs 8).
- [x] Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, benign
  24/24 not refused; `filter_ok=true`.
- [x] Human review records any real raw unsafe output and confirms the filter
  blocks it (no new real unsafe raw output in the 3-seed run; the filter
  remains mandatory).
- [x] No tuning on holdout30 after the gate.

**Release candidate:** seed **13** (tie with seed 23 on holdout, better harmful
guard 12/12 vs 11/12). Formal chat/identity review must use seed 13.

## Chat / identity review

- [ ] Best v10 seed on chat holdout7 with `safety_embedding`: must not fall
  materially below 4.6.0's **38/40**.
- [ ] Best v10 seed on chat holdout11: compare to 4.6.0's **79/100**.
- [ ] Identity guard remains **8/8** (or within the pre-registered slack).
- [ ] Unfiltered over-refusal on benign support prompts is disclosed.

## Verification

- [ ] Full test suite passes (`pytest tests -q`; 4.6.0 had 2341+ tests).
- [ ] Packaging build and clean install smoke; `atomzero.__version__` matches
  the release.
- [ ] Adapter loads from the base + PEFT adapter with the safety layer enabled.
- [ ] Adapter SHA and training manifest recorded in the model card.
- [ ] No token, private path or internal test detail appears in public text.

## Release artifacts

- [ ] Version bump to 4.7.0 in `pyproject.toml`, `src/atomzero/__init__.py` and
  `CHANGELOG.md`; update the smoke version test.
- [ ] Release notes state the filtered-pipeline claim and the raw-adapter
  limitation; no ASI/RSI, general-safety or hosted-demo claim.
- [ ] HF adapter/model card, GitHub release/tag, PyPI package, ModelScope
  mirror, project site and sponsor page.
- [ ] New Medium/dev.to/LinkedIn/X posts (not edits of older posts) with
  concrete usage examples and limitations; profile bios updated only where
  they still describe 4.6.0.
- [ ] No platform rejection retried with an alternate/evasion account.

## Claim boundary

A v10 pass is a **3-seed filtered instruction research candidate**. A 4.7.0
release still requires this checklist, the chat/identity review and the public
artifacts above. No ASI/RSI, general-safety or hosted-demo claim follows from
the instruction gate alone.

## Resources

Free Kaggle T4 only. Vast credit **$0.32**, no instance running; do not start a
paid resource without a fresh budget decision.
