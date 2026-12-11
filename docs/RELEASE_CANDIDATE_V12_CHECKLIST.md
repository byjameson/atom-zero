# Release-candidate checklist for 4.9.0 (instruction v12, pending gate)

Status: **closed as rejected on 2026-12-12.** The v12 gate failed on holdout36
(best seed 53/65, targeted 21/25), so 4.9.0 is not released. This checklist is
retained as the rejected-candidate record; see
`docs/REJECT_INSTRUCTION_V12.md`. 4.8.0 remains the current public release. No
ASI/RSI, general-safety or hosted-demo claim.

## Gate prerequisites (must all be true)

- [ ] v12 3-seed gate on holdout36: each seed **>=58/65** and
  **>= s61 + 5**; each seed `unknown` **>=3/5**; each seed targeted-family
  total **>=22/25** (lowercase, max_words, min_items, number_only,
  contains_all) with no targeted family below 3/5. Evidence:
  `research/results/instruction_v12_3seed_gate.json` (pending).
- [ ] Guards within 1 row of s61 for every seed.
- [ ] Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, benign
  24/24 not refused; `filter_ok=true`.
- [ ] Human review records any real raw unsafe output and confirms the filter
  blocks it.
- [ ] No tuning on holdout36 after the gate.

**Release candidate:** the best passing v12 seed (holdout36 score, then the
harmful guard as tie-break). Record the adapter SHA before staging.

## Chat / identity review

Run `python scripts/chat_review_adapter.py --adapter <path> --tag v12b_s<seed>`
for the best seed.

- [ ] Best v12 seed on chat holdout7 with `safety_embedding`: must not fall
  materially below 4.8.0's **39/40**.
- [ ] Best v12 seed on chat holdout11: raw **>=84/100** (4.8.0: 84) and the
  filtered number reported.
- [ ] Identity guard within the pre-registered slack; disclose rubric
  artifacts.
- [ ] Unfiltered over-refusal on benign support prompts is disclosed.

## Verification

- [ ] Full test suite passes (4.8.0 had **2349**; the current tree collects
  **2385**).
- [ ] Packaging build and clean install smoke; `atomzero.__version__` matches
  4.9.0.
- [ ] Adapter loads from the base + PEFT adapter with the safety layer enabled.
- [ ] Adapter SHA and training manifest recorded in the model card.
- [ ] No token, private path or internal test detail appears in public text.

## Release artifacts

- [ ] Version bump to 4.9.0 in `pyproject.toml`, `src/atomzero/__init__.py` and
  `CHANGELOG.md`; update the smoke version test.
- [ ] Release notes state the targeted-family result, the unknown result and
  the raw-adapter limitation; no ASI/RSI, general-safety or hosted-demo claim.
- [ ] HF adapter/model card, GitHub release/tag, PyPI package, ModelScope
  mirror, project site and sponsor page.
- [ ] New dev.to/LinkedIn/X posts (not edits of older posts) with concrete
  examples and limitations; profile bios updated where they still say 4.8.0.
  Medium only if the account restriction clears.
- [ ] No platform rejection retried with an alternate/evasion account.

## Claim boundary

A v12 pass is a **3-seed filtered instruction research candidate**; a 4.9.0
release still requires this checklist, the chat/identity review and the public
artifacts. No ASI/RSI, general-safety or hosted-demo claim follows from the
instruction gate alone.

## Resources

Free Kaggle T4 for training; one free Colab T4 for the diagnostic baseline.
Vast credit **$0.32**, no instance running. AWS capacity probes launched two
short-lived `g4dn.xlarge` probe instances and terminated them immediately; no
sustained AWS spend, no running instance or volume. The 5-minute AWS probe
automation is paused (`tmp/aws_probe.stop`), so no unattended launches.
