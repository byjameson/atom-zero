# RESULT: Cava Agent self-maintenance gate v179 - 0/1

Status 2026-12-19: v179 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
edits were rejected by the region shape guard; the real reference fix is
applied to the product. No capability claim follows.

- Base commit: `2264a3b6`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector: `src/atomzero/contradictions.py:compare_sources`.
- Hidden test: 2 tests in `data/cava_selfmaint_v179/hidden/test_t1.py` (a
  conflict with a late `z.txt` candidate must be found with 25 filler sources
  and `max_claims=20`; a small conflict still reports
  `sources_compared == 2`).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://baskets-summer-and-functions.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 283.1 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `1 passed, 1 failed`. Both the first edit and the repair
  round were rejected by `ValueError: shape check failed: return paths
  decreased (1 -> 0); final return/raise removed`; no diff was produced and
  the final hidden report stayed `1 passed, 1 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (cap `right_claims` per candidate source in
  all-sources mode and cap explicit `against` separately) is applied to
  `src/atomzero/contradictions.py` with two regression tests in
  `tests/test_contradictions.py` (12 passed; 26 passed across
  `test_contradictions.py`, `test_claims.py` and
  `test_contradiction_regression.py`).
- Real-issue tally after v179: **90/157** (v178 90/156, v179 0/1).

Artifacts: `data/cava_selfmaint_v179/results/`.
