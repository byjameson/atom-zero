# RESULT: Cava Agent self-maintenance gate v186 - 0/1

Status 2026-12-20: v186 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model
edit attempts were rejected by the shape guard (`diff_lines: 0`). The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `9e1161e4`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector: `src/atomzero/proactive.py:build_candidate`.
- Hidden tests: 2 tests in `data/cava_selfmaint_v186/hidden/test_t1.py`
  (ack after a candidate built with a transient config keeps reason;
  check-in decision is still due with transient config).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://truth-net-terms-hawaiian.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 289.9 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `1 passed, 1 failed`; model replace on `build_candidate`;
  edit failed with `ValueError: shape check failed: return paths decreased
  (9 -> 1); final return/raise removed`; repair model call returned the same
  edit and repair failed with the same shape error; final hidden report
  stayed `1 passed, 1 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (record the check-in candidate's reason in
  `state["pending"]` inside `build_candidate` before saving, mirroring the
  `next_tick` behavior, so an ack after a transient-config check-in keeps
  `last_reason = "check_in"` and duplicate suppression works) is applied to
  `src/atomzero/proactive.py`; the two hidden tests are added to
  `tests/test_proactive.py` (29 passed).
- Real-issue tally after v186: **91/164** (v185 91/163, v186 0/1).

Artifacts: `data/cava_selfmaint_v186/results/`.
