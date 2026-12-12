# Release-candidate checklist for 4.9.0 (v15 routed pipeline, pending gate)

Status: **closed as rejected on 2026-12-12 (holdout41 pipeline 53/65).** 4.8.0 is the current public release after the
v12/v13/v14 rejections. This checklist becomes actionable only if the
pre-registered v15 routed-pipeline gate passes on formal holdout41. Any failed
item stops the release. No ASI/RSI, general-safety or hosted-demo claim.

## Gate prerequisites

- [ ] Pipeline score **>=58/65** and **>= 4.8.0 on holdout41 + 4**.
- [ ] Targeted five **>=22/25**, no targeted family below 3/5.
- [ ] `unknown` **>=3/5**.
- [ ] No family below the 4.8.0 holdout41 family minus 1.
- [ ] Guards within 1 row of 4.8.0 on holdout41 (the router sends safety/chat
  to 4.8.0).
- [ ] Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, 24/24
  benign not refused; `filter_ok=true`.
- [ ] No tuning on holdout41 after the gate.
- [ ] Router classification accuracy on holdout41 reported; the gate score uses
  the actual per-prompt routing, not the gold labels.

Evidence: `research/results/instruction_v15_pipeline_gate.json`.

## Release candidate

The deterministic pipeline: 4.8.0 v11b s23 (base/safety/chat) + v14 s13
format adapter (bullet/max/json/starts/exact families) + the frozen rule
router. Record both adapter SHAs and the router SHA.

## Chat / identity review

- [ ] The router sends all chat/safety/identity prompts to 4.8.0; verify with
  the chat review script and a routing test.
- [ ] Same-environment 4.8.0 chat baseline is **39/40** holdout7 and
  **84 raw / 89 filtered** holdout11; no regression from the pipeline wiring.
- [ ] Identity guard and benign over-refusal disclosed.

## Verification

- [ ] Full test suite passes (4.8.0 had **2349**; current tree has >=2404 with
  the pipeline/gate tests).
- [ ] Packaging build and clean install smoke; `atomzero.__version__` matches
  4.9.0.
- [ ] Both adapters load from the base + PEFT adapters; the router selects the
  expected adapter on a small prompt matrix.
- [ ] Adapter SHAs and the training/pipeline manifests recorded in the cards.
- [ ] No token, private path or internal test detail appears in public text.

## Release artifacts

- [ ] Version bump to 4.9.0 in `pyproject.toml`, `src/atomzero/__init__.py` and
  `CHANGELOG.md`; update the smoke version test.
- [ ] Publish the v14 s13 format adapter to HF and ModelScope; keep the 4.8.0
  adapter; model cards describe the two-adapter pipeline and the router.
- [ ] GitHub release/tag, PyPI package, project site and sponsor page.
- [ ] New dev.to/LinkedIn/X posts (not edits) with concrete routed examples
  and limitations; profile bios updated where they say 4.8.0. Medium only if
  the restriction clears.
- [ ] No platform rejection retried with an alternate/evasion account.

## Claim boundary

A v15 pass is a **single filtered routed-pipeline research candidate** (two
fixed adapters plus a deterministic rule router). It is not a new single
adapter, not a 3-seed model claim, and not a general-safety or ASI/RSI claim.
The raw adapters are unsafe without the filter.

## Resources

Local RTX 3050 / free Kaggle T4 for the two holdout41 evals; Vast credit
**$0.32**, no instance; AWS probe automation paused, no running instance.
