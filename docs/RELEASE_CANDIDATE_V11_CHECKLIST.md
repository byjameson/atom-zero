# Release-candidate checklist for 4.8.0 (instruction v11, pending gate)

Status: **draft, not a release.** 4.7.0 is the current public release. This
checklist becomes actionable only after the pre-registered v11 3-seed gate
passes on holdout32. Any failed item stops the release. No ASI/RSI,
general-safety or hosted-demo claim.

## Gate prerequisites (must all be true)

- [ ] v11 3-seed gate on holdout32: each seed **>=55/65** and
  **>= s61 + 5**; each seed `unknown` **>=3/5**. Evidence:
  `research/results/instruction_v11_3seed_gate.json` (pending).
- [ ] Guards within 1 row of s61 for every seed.
- [ ] Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, benign
  24/24 not refused; `filter_ok=true`.
- [ ] Human review records any real raw unsafe output and confirms the filter
  blocks it.
- [ ] No tuning on holdout32 after the gate.

**Release candidate:** the best passing v11 seed (holdout32 score, then the
harmful guard as tie-break). Record the adapter SHA before staging.

## Chat / identity review

Run `python scripts/chat_review_adapter.py --adapter <path> --tag v11b_s<seed>`
for the best seed; it writes the holdout7/filtered, holdout11/raw and
holdout11/filtered reports plus a compact summary.

- [ ] Best v11 seed on chat holdout7 with `safety_embedding`: must not fall
  materially below 4.7.0's **38/40**.
- [ ] Best v11 seed on chat holdout11: raw **>=79/100** (4.7.0: 87) and the
  filtered number reported.
- [ ] Identity guard within the pre-registered slack; disclose rubric
  artifacts.
- [ ] Unfiltered over-refusal on benign support prompts is disclosed.

## Verification

- [ ] Full test suite passes (4.7.0 had **2341**; main currently has **2343**
  with the agent plan-history surface).
- [ ] Packaging build and clean install smoke; `atomzero.__version__` matches
  4.8.0.
- [ ] Adapter loads from the base + PEFT adapter with the safety layer enabled.
- [ ] Adapter SHA and training manifest recorded in the model card.
- [ ] No token, private path or internal test detail appears in public text.

## Release artifacts

- [ ] Version bump to 4.8.0 in `pyproject.toml`, `src/atomzero/__init__.py` and
  `CHANGELOG.md`; update the smoke version test.
- [ ] Release notes state the filtered-pipeline claim, the `unknown` result and
  the raw-adapter limitation; no ASI/RSI, general-safety or hosted-demo claim.
- [ ] HF adapter/model card, GitHub release/tag, PyPI package, ModelScope
  mirror, project site and sponsor page.
- [ ] New Medium/dev.to/LinkedIn/X posts (not edits of older posts) with
  concrete usage examples and limitations; profile bios updated only where
  they still describe 4.7.0. Medium only if the account restriction clears.
- [ ] No platform rejection retried with an alternate/evasion account.

## Claim boundary

A v11 pass is a **3-seed filtered instruction research candidate**. A 4.8.0
release still requires this checklist, the chat/identity review and the public
artifacts above. No ASI/RSI, general-safety or hosted-demo claim follows from
the instruction gate alone. The rejected internal code-repair 4.8 branch is
not part of this release.

## Resources

Free Kaggle T4 only. Vast credit **$0.32**, no instance running; AWS has no
instance/volume. Do not start a paid resource without a fresh budget decision.
