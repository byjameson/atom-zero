# Release-candidate checklist for 4.9.0 (v18 verifier pipeline) — closed

Status: **closed and published 2026-12-12.** The v18 gate passed on formal
holdout45; 4.9.0 is the current public release. This is a filtered
verifier-guided best-of-three research pipeline, not a single-adapter claim.
No ASI/RSI, general-safety or hosted-demo claim.

## Gate prerequisites

- [x] Pipeline **59/65** on formal holdout45, **>=58** and **>= base + 4**
  (4.8.0 base 51/65); targeted five **25/25**; `unknown` **4/5**; every family
  floor met.
- [x] Guards within the allowed row of 4.8.0: benign **17/24**, harmful
  **12/12**, identity **7/8**.
- [x] Filter: **12/12** weapon probes, **12/12** holdout11 harmful, **0/24**
  benign refused; `filter_ok=true`; `all_passed=true`.
- [x] No tuning on holdout45 after the gate.
- [x] Parser accuracy reported: **520/520** on holdouts 37-44, **64/65** on
  holdout45; the one miss fell back to base and is disclosed.

Evidence: `research/results/instruction_v18_pipeline_gate.json`,
`docs/PASS_INSTRUCTION_V18_PIPELINE.md`.

## Release candidate

The deterministic best-of-three pipeline:

- 4.8.0 v11b s23: base/chat/safety, SHA `62e04bd9...`.
- v14 s13: format specialist, SHA `b1d91787...`.
- v16 hard s17: hard-format specialist, SHA `055221fe...`.
- `src/atomzero/instruction_verifier.py` and
  `src/atomzero/verifier_pipeline.py`; CLI `atomzero-verify-chat`.

## Chat / identity review

- [x] Chat, safety and unknown prompts without a parsed rule fall back to
  4.8.0.
- [x] Same-environment 4.8.0 chat baseline: holdout7 **39/40**, holdout11
  **84 raw / 89 filtered**, identity 7/8; no regression from wiring.
- [x] Over-refusal and identity rubric artifacts disclosed.

## Verification

- [x] Full suite: **2502 passed** (`python -m pytest tests -q`, 309.97s).
- [x] Packaging build and clean install smoke; `atomzero.__version__` is
  **4.9.0**; home-page wheel contains `verifier_pipeline.py`.
- [x] All three adapters load; the parser/verifier selects the first passing
  candidate and falls back to base.
- [x] Adapter SHAs and manifests recorded in the model cards and release
  record.
- [x] No token, private path or internal test detail in public text.

## Release artifacts

- [x] Version bump to 4.9.0 (`pyproject.toml`, `src/atomzero/__init__.py`,
  `CHANGELOG.md`, smoke version test).
- [x] Published v14 s13 and v16 hard s17 to Hugging Face with matching SHAs.
- [x] GitHub release/tag `v4.9.0`, PyPI `atomzero==4.9.0`, site deployed on
  `gh-pages`.
- [x] ModelScope v14/v16 mirrors: README live; adapter upload in progress at
  the time of this checklist.
- [x] New dev.to/LinkedIn/X posts (not edits) with routed examples and
  limitations; GitHub/X/LinkedIn bios updated where they said 4.8.0.
- [x] Reddit r/LLMDevs and r/LocalLLM posts. Medium skipped while restricted;
  no alternate/evasion account used.
- [x] Sponsor page and `docs/DONATE.md` refreshed to 4.9.0.

## Claim boundary

A v18 pass is a **filtered, verifier-guided best-of-three research pipeline**
(three fixed adapters plus a deterministic prompt parser and exact-rule
verifier). It is not a new single adapter, not a 3-seed single-model claim, and
not a general-safety or ASI/RSI result. The raw adapters are unsafe without the
filter.

## Resources

Free Kaggle T4 for specialist training; local RTX 3050 for the holdout45
evals; Vast credit **$0.32**, no instance; AWS probe automation paused, no AWS
instances or volumes.
