# RESULT: Cava Agent self-maintenance gate v178 - 0/1

Status 2026-12-19: v178 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
edit did not pass the hidden suite; the real reference fix is applied to the
product. No capability claim follows.

- Base commit: `fefd89b1`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/contradictions.py:_numbers_and_measures`.
- Hidden test: 2 tests in `data/cava_selfmaint_v178/hidden/test_t1.py` (a
  negative percent measure and a grouped negative amount must keep the minus
  sign and produce `numeric_mismatch`).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://pins-circus-municipal-viewing.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 183.6 s; model calls 3, edit steps 2, `diff_lines: 22`.
- Trace: baseline `0 passed, 2 failed` (`assert ['1500'] == ['-1500']`). The
  edit hoisted `match.group("number")` into a local `number` variable but did
  not add leading-sign handling, so both hidden tests still failed; the
  repair round returned an identical function body and was rejected by the
  no-op guard. Final hidden report: `0 passed, 2 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (preserve a leading minus/Unicode minus on
  measures and numbers, leaving dates/ranges/identifiers unchanged) is
  applied to `src/atomzero/contradictions.py` with two regression tests in
  `tests/test_contradictions.py` (10 passed; 22 passed across
  `test_contradictions.py`, `test_claims.py` and
  `test_contradiction_regression.py`).
- Real-issue tally after v178: **90/156** (v177 90/155, v178 0/1).

Artifacts: `data/cava_selfmaint_v178/results/`.
