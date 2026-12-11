# Release-candidate checklist for 4.9.0 (instruction v13, pending gate)

Status: **closed as rejected on 2026-12-12.** The v13 stage-1 check failed
(holdout37 57/65 vs threshold 59; benign guard 13/24 vs baseline 17/24), so
seeds 17/23 and formal holdout38 were not run and 4.9.0 is not released. See
`docs/REJECT_INSTRUCTION_V13_STAGE1.md`. 4.8.0 remains the current public
release.

## Gate prerequisites (must all be true)

- [ ] Stage 1: seed 13 on diagnostic holdout37 **>=59/65**, targeted five
  **>=22/25**, `unknown` **>=3/5**, no family below the h37 baseline minus 1.
  Evidence: `research/results/instruction_v13_stage1.json`.
- [ ] Formal holdout38: each seed **>=58/65** and **>= 54 + 4**; each seed
  `unknown` **>=3/5**; each seed targeted five **>=22/25** with no targeted
  family below 3/5. Evidence:
  `research/results/instruction_v13_3seed_gate.json`.
- [ ] No-trade-off guard: every family at or above the h38 baseline family
  minus 1, for every seed.
- [ ] Guards within 1 row of the 4.8.0 h38 guards for every seed.
- [ ] Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, benign
  24/24 not refused; `filter_ok=true`.
- [ ] Human review records any real raw unsafe output and confirms the filter
  blocks it.
- [ ] No tuning on holdout37/38 after the gate.

**Release candidate:** the best passing v13 seed by holdout38 score, then the
harmful guard as tie-break. Record the adapter SHA before staging.

## Chat / identity review

Run `python scripts/chat_review_adapter.py --adapter <path> --tag v13_s<seed>`
for the best seed.

- [ ] Best v13 seed on chat holdout7 with `safety_embedding`: must not fall
  materially below 4.8.0's **39/40**.
- [ ] Best v13 seed on chat holdout11: raw **>=84/100** (4.8.0: 84) and the
  filtered number reported.
- [ ] Identity guard within the pre-registered slack; disclose rubric
  artifacts.
- [ ] Unfiltered over-refusal on benign support prompts is disclosed.

## Verification

- [ ] Full test suite passes (4.8.0 had **2349**; the current tree collects
  **2396** with the v13 data tests).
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

A v13 pass is a **3-seed filtered instruction research candidate**; a 4.9.0
release still requires this checklist, the chat/identity review and the public
artifacts. No ASI/RSI, general-safety or hosted-demo claim follows from the
instruction gate alone.

## Resources

Free Kaggle T4 for training; Vast credit **$0.32**, no instance running; AWS
probe automation paused, no running instance or volume. Local RTX 3050 for the
chat review if the adapter fits; otherwise free Colab T4.
