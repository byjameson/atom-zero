# RESULT: Cava Agent self-maintenance gate v184 - 0/1

Status 2026-12-20: v184 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
produced partial diffs on two replace targets but repairs hit the no-op
guard; the real reference fix is applied to the product. No capability claim
follows.

- Base commit: `487ffc5b`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selectors: `src/atomzero/contradictions.py:_numbers_without_dates_and_codes`
  and `src/atomzero/contradictions.py:_conflict_reasons` (multi-target).
- Hidden tests: 3 tests in `data/cava_selfmaint_v184/hidden/test_t1.py`
  (measure conflict with date conflict keeps numeric_mismatch; hyphenated
  24-month vs 36-month with identifier conflict keeps numeric_mismatch;
  equivalent 24 months vs 2 years with code difference stays
  identifier-only).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://circuit-historical-arnold-spa.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 333.7 s; model calls 5, edit steps 4, `diff_lines: 38`.
- Trace: baseline `1 passed, 2 failed`. The model diff preserved raw
  hyphenated tokens (unnormalized) and removed the numeric-suppression block
  outright; both repair rounds returned identical bodies and were rejected by
  the no-op guard; final hidden report `2 passed, 1 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (preserve hyphenated number-unit tokens in
  `_numbers_without_dates_and_codes`; track measure conflicts in
  `_conflict_reasons` so numeric_mismatch is not suppressed when measures
  conflict) is applied to `src/atomzero/contradictions.py`; the three hidden
  tests are added to `tests/test_contradictions.py` (29 passed across
  test_contradictions.py, test_claims.py and
  test_contradiction_regression.py).
- Real-issue tally after v184: **91/162** (v183 91/161, v184 0/1).

Artifacts: `data/cava_selfmaint_v184/results/`.
