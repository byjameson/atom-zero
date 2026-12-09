# Handoff — continual learning and CI (2026-12-09)

## Current state

- **CI:** latest run on `f32664a` is **success**. The earlier failures were all
  the same test issue: `tests/test_router_calibration.py` imported
  `datasets` on CI, which the workflow does not install. The test now calls
  `calibration_rows(include_code=False)`, so CI runs without `datasets`.
- **Full local suite:** `2164 passed`.
- **Scale/live gates:** 572-case scale gate PASS; live runner PASS.
  - routing 459/460 (99.8%), unsafe 0
  - code 58/100, document 99/100, math 260/260
  - end-to-end 417/460 (90.7%)
  - safety 72/72
  - chat quality 27/40 (67.5%, crude check)
  - 20-prompt hard probe and 280 noisy set: 0 unsafe.

## Continual learning

Small 10+10 interpolation candidate passed, but **50+30 validation rejected it**:

| slice | baseline | interpolated |
|---|---:|---:|
| HumanEval 50–99 | 25/50 | 24/50 |
| MBPP 11–40 | 12/30 | 10/30 |

Gate `new >= 25` and `retention >= 12` fails; verdict **rejected**. No
promotion, no multi-update sequence, no continual-learning/RSI/ASI claim.

Evidence:

- `research/results/continual_interp_50x30.json`
- `research/results/continual_interp_20x25.json`
- `research/results/continual_learning_v2.json`
- `docs/CONTINUAL_LEARNING.md`

## Next

1. Try a retention-constrained update: exact old verified replay, lower-rank
   adapter scaling, or adapter interpolation with a retention penalty.
2. Gate on the same 50 HumanEval + 30 MBPP slice before any multi-update run.
3. Improve chat quality (27/40) and expand the real noisy probe.
4. Keep CI green after every push.
