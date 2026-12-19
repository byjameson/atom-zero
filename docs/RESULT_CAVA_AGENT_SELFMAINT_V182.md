# RESULT: Cava Agent self-maintenance gate v182 - 0/1

Status 2026-12-19: v182 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model
edit attempts were rejected by the region shape guard; the real reference fix
is applied to the product. No capability claim follows.

- Base commit: `68895e65`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector: `src/atomzero/agent_runner.py:run_packet`.
- Hidden tests: 2 tests in `data/cava_selfmaint_v182/hidden/test_t1.py`
  (empty runner must raise without creating a worktree/branch and a valid
  retry must succeed; missing opt-in must reject before creating a worktree).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://ricky-appliances-thread-test.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 293.4 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `1 passed, 1 failed`. Both the first edit and the repair
  round were rejected by `ValueError: shape check failed: return paths
  decreased (3 -> 2); final return/raise removed`; no diff was produced and
  final hidden stayed `1 passed, 1 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (validate and normalize `runner_command`
  before `prepare`, rejecting an empty command without creating a worktree or
  branch; use the prepared command after preparing) is applied to
  `src/atomzero/agent_runner.py`; the hidden tests are added to
  `tests/test_agent_runner.py` (46 passed).
- Real-issue tally after v182: **90/160** (v181 90/159, v182 0/1).

Artifacts: `data/cava_selfmaint_v182/results/`.
