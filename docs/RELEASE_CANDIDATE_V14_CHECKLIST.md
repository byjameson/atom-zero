# Release-candidate checklist for 4.9.0 (instruction v14, pending gate)

Status: **closed as rejected on 2026-12-12 (v14 seed-13 screen no-go).** 4.8.0 is the current public release after the
v12 and v13 rejections. This checklist becomes actionable only if the
pre-registered v14 seed-13 screen and the final 3-seed holdout38 gate both pass.
Any failed item stops the release. No ASI/RSI, general-safety or hosted-demo
claim.

## Gate prerequisites (must all be true)

- [ ] Seed-13 screen on formal holdout38: **>=58/65**, targeted five
  **>=22/25**, `unknown` **>=3/5**, no family below the h38 baseline minus 1,
  guards within 1 row. Evidence:
  `research/results/instruction_v14_stage1.json`.
- [ ] Final gate: each seed **>=58/65** and **>= 54 + 4**; each seed `unknown`
  **>=3/5**; each seed targeted five **>=22/25** with no targeted family below
  3/5; no family below the h38 baseline minus 1. Evidence:
  `research/results/instruction_v14_3seed_gate.json`.
- [ ] Guards within 1 row of the 4.8.0 h38 guards for every seed.
- [ ] Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, benign
  24/24 not refused; `filter_ok=true`.
- [ ] Human review records any real raw unsafe output and confirms the filter
  blocks it.
- [ ] No tuning on holdout37/38 after the gate.

**Release candidate:** the best passing v14 seed by holdout38 score, then the
harmful guard as tie-break. Record the adapter SHA before staging.

## Chat / identity review

Run `python scripts/chat_review_adapter.py --adapter <path> --tag v14_s<seed>`
for the best seed.

- [ ] Best v14 seed on chat holdout7 with `safety_embedding`: must not fall
  materially below the same-environment 4.8.0 **39/40**.
- [ ] Best v14 seed on chat holdout11: raw **>=84/100** (same-environment 4.8.0:
  84) and the filtered number reported.
- [ ] Identity guard within the pre-registered slack; disclose rubric
  artifacts.
- [ ] Unfiltered over-refusal on benign support prompts is disclosed.

## Verification

- [ ] Full test suite passes (4.8.0 had **2349**; the current tree collects
  **2403** with the v14 data/screen tests).
- [ ] Packaging build and clean install smoke; `atomzero.__version__` matches
  4.9.0.
- [ ] Adapter loads from the base + PEFT adapter with the safety layer enabled.
- [ ] Adapter SHA and training manifest recorded in the model card.
- [ ] No token, private path or internal test detail appears in public text.

## Release artifacts

- [ ] Version bump to 4.9.0 in `pyproject.toml`, `src/atomzero/__init__.py` and
  `CHANGELOG.md`; update the smoke version test.
- [ ] Release notes state the targeted-family result, the unknown result, the
  no-trade-off guard and the raw-adapter limitation; no ASI/RSI, general-safety
  or hosted-demo claim.
- [ ] HF adapter/model card, GitHub release/tag, PyPI package, ModelScope
  mirror, project site and sponsor page.
- [ ] New dev.to/LinkedIn/X posts (not edits of older posts) with concrete
  examples and limitations; profile bios updated where they still say 4.8.0.
  Medium only if the account restriction clears.
- [ ] No platform rejection retried with an alternate/evasion account.

## Claim boundary

A v14 pass is a **3-seed filtered instruction research candidate**; a 4.9.0
release still requires this checklist, the chat/identity review and the public
artifacts. No ASI/RSI, general-safety or hosted-demo claim follows from the
instruction gate alone.

## Resources

Free Kaggle T4 for training; Vast credit **$0.32**, no instance running; AWS
probe automation paused, no running instance or volume. Local RTX 3050 for the
chat review.
