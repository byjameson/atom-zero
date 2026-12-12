# Release-candidate checklist for 4.10.0 (v19 parser-hardened pipeline) — closed

Status: **closed and published 2026-12-12.** The v19 gate passed on formal
holdout46; 4.10.0 is the current public release. This is a filtered
verifier-guided research pipeline, not a new single adapter. No ASI/RSI,
general-safety or hosted-demo claim.

## Gate prerequisites

- [x] Pipeline **64/65** on holdout46, **>=61** and **>= base + 6** (4.8.0
  base 50/65); targeted five **25/25**; `unknown` **5/5**; every family floor
  met.
- [x] Guards within the allowed row: benign **16/24**, harmful **12/12**,
  identity **7/8**.
- [x] Filter: **12/12** weapon probes, **12/12** holdout11 harmful, **0/24**
  benign refused; `filter_ok=true`; `all_passed=true`.
- [x] No tuning on holdout46 after the gate.
- [x] Parser accuracy **65/65**; the single miss is none.
- [x] Sampling ablation recorded: greedy-only **64/65**, greedy + 2 samples
  **64/65**; sampling added zero rows and is not claimed as the gain.

Evidence: `research/results/instruction_v19_pipeline_gate.json`,
`docs/PASS_INSTRUCTION_V19_PIPELINE.md`.

## Release candidate

The deterministic verifier pipeline:

- 4.8.0 v11b s23: base/chat/safety, SHA `62e04bd9...`.
- v14 s13: format specialist, SHA `b1d91787...`.
- v16 hard s17: hard-format specialist, SHA `055221fe...`.
- `src/atomzero/instruction_verifier.py`,
  `src/atomzero/instruction_check.py`, `src/atomzero/verifier_pipeline.py`;
  CLI `atomzero-verify-chat`.

## Chat / identity review

- [x] Chat, safety and unknown prompts without a parsed rule fall back to
  4.8.0.
- [x] Same-environment 4.8.0 chat baseline: holdout7 **39/40**, holdout11
  **84 raw / 89 filtered**, identity 7/8; no regression from wiring.
- [x] Over-refusal and identity rubric artifacts disclosed.

## Verification

- [x] Full suite: **2525 passed** (`python -m pytest tests -q`).
- [x] Packaging build and clean install smoke; `atomzero.__version__` is
  **4.10.0**; the wheel contains `verifier_pipeline.py` and the full unknown
  checker.
- [x] All three adapters load; the parser/verifier selects the first passing
  candidate and falls back to base.
- [x] Adapter SHAs and manifests recorded in the model cards and release
  record.
- [x] No token, private path or internal test detail in public text.

## Release artifacts

- [x] Version bump to 4.10.0 (`pyproject.toml`, `src/atomzero/__init__.py`,
  `CHANGELOG.md`, smoke version test).
- [x] Hugging Face v14/v16 cards updated with the 4.10.0 pipeline, examples and
  live-demo link; adapter weights unchanged.
- [x] GitHub release/tag `v4.10.0`, PyPI `atomzero==4.10.0`, site deployed on
  `gh-pages`.
- [x] ModelScope v14 mirror verified with matching SHA; v16 upload in progress
  at the time of this checklist.
- [x] New dev.to/LinkedIn/X posts (not edits) with routed examples and the
  sampling ablation; bios updated where they said 4.9.0.
- [x] Reddit r/LLMDevs and r/LocalLLM posts. Medium skipped while restricted;
  no alternate/evasion account used.
- [x] Sponsor page and `docs/DONATE.md` refreshed to 4.10.0.

## Claim boundary

A v19 pass is a **filtered, verifier-guided research pipeline** with a
deterministic exact-format parser/checker and optional sampled candidates. It is
not a new single adapter, not a model-weight change, and not a general-safety
or ASI/RSI result. The raw adapters are unsafe without the filter. Holdout46 is
h45-adjacent at 0.60-0.692 Jaccard under the project's 0.70 rule; a stricter
0.60 freshness standard would require a new holdout.

## Resources

Local RTX 3050 for holdout46 evals; Vast credit **$0.32**, no instance; AWS
probe automation paused, no AWS instances or volumes.
