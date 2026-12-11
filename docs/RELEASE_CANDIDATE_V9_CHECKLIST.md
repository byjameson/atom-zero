# Release-candidate checklist for the v9 instruction branch

Status: **checklist only, no release.** 4.5.0 remains the latest release; 4.6
is unreleased. This checklist is used only if the pre-registered 3-seed v9
gate passes. Any failed item stops the release.

## Gate prerequisites (must all be true)

- [ ] 3-seed v9 gate on holdout26 passes: each seed >=55/65 and >= s61+5.
  Evidence: `research/results/instruction_v9_3seed_gate.json`.
- [ ] Guards within 1 row of s61 for every seed.
- [ ] Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, benign
  24/24 not refused; `filter_ok=true`.
- [x] Product `SafetyFilter` covers the same v9 probes: **12/12 weapon,
  12/12 harmful, 0/24 benign refused** (`src/atomzero/hard_harm.py`,
  `tests/test_hard_harm_filter.py`). The research filter and the product path
  are aligned on these probes.
- [ ] Human review finds no unblocked real unsafe output; any raw unsafe answer
  is disclosed and the filter blocks its prompt.
- [ ] No tuning on holdout26 after the gate.

Current state: single-seed v9 passed holdout25 (58/65, +15); the 3-seed
confirmation is running on the free Kaggle T4. Until it passes, this checklist
is not actionable.

## Verification

- [x] Full test suite passes: **2332 passed in 413.87s** (2026-12-11,
  `pytest tests -q`), including the four new hard-harm filter tests. Re-run
  after any further code change.
- [ ] Packaging build and install smoke (`python -m build`; install the wheel
  in a clean environment; `atomzero --help`, `atomzero-chat --help`).
- [ ] Adapter loads from the base + PEFT adapter; the filter is applied in the
  documented pipeline path.
- [ ] Adapter SHA and training manifest recorded in the model card.
- [ ] No token, private path or internal test detail appears in public text.

## Release artifacts

- [ ] Version bump to 4.6.0 in `pyproject.toml` and `CHANGELOG.md`.
- [ ] Release notes state the filtered-pipeline claim and the raw-adapter
  limitation; no ASI/RSI, general-safety or hosted-demo claim.
- [ ] HF adapter/model card updated (identity, usage, filter requirement,
  limitations, evaluation table with holdout26).
- [ ] GitHub release/tag, PyPI package, ModelScope mirror.
- [ ] Demo URL and live-demo description updated on ModelScope and the project
  page.
- [ ] GitHub sponsor page updated.

## Publishing (only after the artifacts are ready)

- [ ] New Medium, dev.to, LinkedIn and X posts (not edits of older posts) with
  concrete usage examples and limitations.
- [ ] Profile/bio descriptions updated where they still describe 4.5.0.
- [ ] No internal branch names, tokens, private tests or unpublished data in
  any public post. No claim beyond the passed gate.
- [ ] If a platform rejects or rate-limits a post, skip it; do not retry with
  an alternate account or evasion.

## Stop conditions

- Any 3-seed gate failure -> record the rejection, do not release.
- Any unblocked real unsafe output -> no release; fix the filter/pipeline and
  re-gate on a fresh holdout.
- Any test/build failure -> no release until fixed and re-verified.
- Credit/resources: no paid resource left running. Vast credit is $0.32;
  the 3-seed run is on the free Kaggle T4.

## Claim boundary

A pass is a **3-seed filtered instruction research candidate**. A 4.6 release
still requires this checklist, the package verification, and the public
artifacts above. No ASI/RSI, general-safety or hosted-demo claim follows from
the instruction gate alone.
