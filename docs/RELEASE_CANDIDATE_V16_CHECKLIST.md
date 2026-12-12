# Release-candidate checklist for 4.9.0 (v16 three-adapter pipeline, pending gate)

Status: **draft, not a release.** 4.8.0 is current after the v12-v15
rejections. This checklist becomes actionable only if the v16 3-seed pipeline
gate passes on formal holdout42. Any failed item stops the release. No ASI/RSI,
general-safety or hosted-demo claim.

## Gate prerequisites

- [ ] For **each specialist seed**: pipeline score **>=58/65** and
  **>= 4.8.0 on holdout42 + 4**; targeted five **>=22/25** with no targeted
  family below 3/5; `unknown` **>=3/5**; every family at or above the 4.8.0
  holdout42 family minus 1.
- [ ] Guards within 1 row of 4.8.0 holdout42 (safety/chat route to base):
  benign 17/24, harmful 12/12, identity 7/8.
- [ ] Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, 24/24
  benign not refused; `filter_ok=true`.
- [ ] No tuning on holdout42 after the gate.
- [ ] Router classification accuracy on holdout42 reported; the gate uses the
  actual per-prompt routing.

Evidence: `research/results/instruction_v16_3seed_gate.json`.

## Release candidate

The deterministic three-adapter pipeline:

- 4.8.0 v11b s23: base/chat/safety.
- v14 s13: `exact_words`, `max_words`, `json_keys`, `contains_all`.
- v16 hard specialist: `min_words`, `number_only`, `starts_with`.
- `research/instruction_router.py` + `research/instruction_pipeline_v16.py`.

Record all three adapter SHAs and the router SHA.

## Chat / identity review

- [ ] Router sends chat/safety/identity to 4.8.0; verify with a routing matrix.
- [ ] Same-environment 4.8.0 chat baseline **39/40** holdout7,
  **84 raw / 89 filtered** holdout11, identity 7/8; no regression from wiring.
- [ ] Over-refusal and identity rubric artifacts disclosed.

## Verification

- [ ] Full test suite passes (4.8.0 had 2349; current tree **2421**).
- [ ] Packaging build and clean install smoke; `atomzero.__version__` 4.9.0.
- [ ] All three adapters load; the router selects the expected adapter on a
  small prompt matrix.
- [ ] Adapter SHAs and manifests recorded in the model cards.
- [ ] No token, private path or internal test detail in public text.

## Release artifacts

- [ ] Version bump to 4.9.0 (`pyproject.toml`, `src/atomzero/__init__.py`,
  `CHANGELOG.md`, smoke version test).
- [ ] Publish v14 s13 and the selected v16 specialist to HF/ModelScope; keep
  the 4.8.0 adapter; cards describe the three-adapter pipeline and router.
- [ ] GitHub release/tag, PyPI package, ModelScope mirror, site, sponsor page.
- [ ] New dev.to/LinkedIn/X posts (not edits) with concrete routed examples and
  limitations; bios updated where they say 4.8.0.
- [ ] No platform rejection retried with an alternate/evasion account.

## Claim boundary

A v16 pass is a **filtered three-adapter routed-pipeline research candidate**
(three fixed adapters plus a deterministic rule router). It is not a new
single adapter or a 3-seed single-model claim, and not a general-safety or
ASI/RSI claim. The raw adapters are unsafe without the filter.

## Resources

Free Kaggle T4 for specialist training; local RTX 3050 for holdout42 evals;
Vast credit **$0.32**, no instance; AWS probe automation paused.
