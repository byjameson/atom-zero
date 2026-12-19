# RESULT: Cava Agent self-maintenance gate v171 - 0/1

Status 2026-12-19: v171 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel (`--protocol
http2`, HF token injected in the server cell). The model failed on the
two-target task; the task is consumed. No capability claim follows.

- Base commit: `41d746d3`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selectors: `src/atomzero/proactive.py:next_tick:find:if ack and decision["due"]:`
  and `--replace src/atomzero/proactive.py:_reason_for_ack`.
- Hidden test: 2 tests in `data/cava_selfmaint_v171/hidden/test_t1.py` (ack
  keeps the shown `check_in` reason after a transient config; a later tick is
  blocked as `duplicate`).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://recreation-cover-beast-soc.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 409.7 s; model calls 7, edit steps 5, `diff_lines: 29`.
- Trace: baseline `2 failed`. The `_reason_for_ack` replacement was rejected
  as a no-op (`returned body is identical to the current function`); the
  `next_tick` block edit left an unclosed brace (`SyntaxError: '{' was never
  closed`, line 1020) on two repair rounds; the no-op/syntax alternation
  exhausted the repair budget with no passing edit applied.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix (pending reason map in
  `next_tick` plus a `_reason_for_ack` fallback) is applied to
  `src/atomzero/proactive.py` with a regression test in
  `tests/test_proactive.py` (27 passed).
- Real-issue tally after v171: **88/149** (v170 88/148, v171 0/1).

Artifacts: `data/cava_selfmaint_v171/results/`.
