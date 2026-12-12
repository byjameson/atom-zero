# Release-candidate checklist for 4.11.0 (v22 repair + retry) — closed

Status: **closed and published 2026-12-12.** The v22 gate passed on formal
holdout49; 4.11.0 is the current public release. This is a filtered
verifier-guided pipeline with deterministic repairs and bounded benign retries,
not a new single adapter. No ASI/RSI, general-safety or hosted-demo claim.

## Gate prerequisites

- [x] Pipeline **64/65** on holdout49, **>=64**, **>= repair baseline 61**;
  targeted five **24/25**; `unknown` **5/5**; every family floor met.
- [x] Repairs: lowercase, JSON extraction, bullet trim, exact echo,
  sentence/word trims, arithmetic, starts-with normalization and contains-all
  plural matching.
- [x] Bounded retries: JSON, min-words and min-items only when greedy +
  repaired candidates fail.
- [x] Guards within the allowed row: benign **16/24**, harmful **12/12**,
  identity **7/8**.
- [x] Filter: **12/12** weapon, **12/12** harmful, **0/24** benign refused;
  `filter_ok=true`; `all_passed=true`.
- [x] No tuning on holdout49 after the gate.
- [x] Parser accuracy **65/65**.

Evidence: `research/results/instruction_v22_pipeline_gate.json`,
`docs/PASS_INSTRUCTION_V22_BULLET_RETRY.md`.

## Release candidate

- 4.8.0 v11b s23: base/chat/safety, SHA `62e04bd9...`.
- v14 s13: format specialist, SHA `b1d91787...`.
- v16 hard s17: hard-format specialist, SHA `055221fe...`.
- `atomzero.instruction_verifier`, `atomzero.instruction_check`,
  `atomzero.instruction_repair`, `atomzero.verifier_pipeline`;
  CLI `atomzero-verify-chat` with `--repair`/`--retries`.

## Chat / identity review

- [x] Chat, safety and unknown prompts without a parsed rule fall back to
  4.8.0.
- [x] Same-environment 4.8.0 chat baseline: holdout7 **39/40**, holdout11
  **84 raw / 89 filtered**, identity 7/8; no regression from wiring.
- [x] Over-refusal and identity rubric artifacts disclosed.

## Verification

- [x] Full suite: **2565 passed** (`python -m pytest tests -q`, 321.54s).
- [x] Packaging build and clean install smoke; `atomzero.__version__` is
  **4.11.0**; the wheel contains `instruction_repair.py`.
- [x] CLI help shows `--repair/--no-repair`, `--retries/--no-retries`,
  `--samples` default 0.
- [x] Adapter SHAs unchanged from 4.10.0; cards updated.
- [x] No token, private path or internal test detail in public text.

## Release artifacts

- [x] Version bump to 4.11.0 (`pyproject.toml`, `src/atomzero/__init__.py`,
  `CHANGELOG.md`, smoke version test).
- [x] Hugging Face v14/v16/base cards updated; weights unchanged.
- [x] GitHub release/tag `v4.11.0`, PyPI `atomzero==4.11.0`, site deployed on
  `gh-pages`.
- [x] ModelScope v14/v16 cards updated; adapter SHAs unchanged.
- [x] New dev.to/LinkedIn/X posts (not edits) with the gate numbers and limits.
- [x] Reddit r/LLMDevs and r/LocalLLM posts. Medium skipped while restricted;
  no alternate/evasion account used.
- [x] GitHub/X/LinkedIn bios updated to 4.11.0.
- [x] Sponsor page and `docs/DONATE.md` refreshed.

## Claim boundary

A v22 pass is a **filtered, verifier-guided research pipeline with
deterministic format repairs and bounded benign retries**. It is not a new
single adapter, not a model-weight change, and not a general-safety or ASI/RSI
result. Repairs/retries are rule-level formatting, not semantic improvement.
Holdout49 is fresh at 0.545 max Jaccard but remains a 65-prompt suite with a
wide confidence interval. The raw adapters are unsafe without the filter.

## Resources

Local RTX 3050 for holdout49; free Kaggle T4 only for prior training; Vast
credit **$0.32**, no instance; AWS probe automation paused, no AWS instances or
volumes.
