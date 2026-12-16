# RESULT: Cava Agent self-maintenance gate v129 - 0/1

Status 2026-12-16: v129 failed **0/1** in the VPS-relayed bounded unattended
session (v129-v131; `threshold 0`, `max-failures 2`). The model endpoint was
lost during the run, so no edit was produced; task consumed, not reusable. No
capability claim follows.

- Base commit: `03d21a41`; `gate_loop --validate` reported `verdict: ok`
  before the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/memory_ledger.py:MemoryLedger.verify:find:missing = REQUIRED_KEYS - set(event)`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v129/hidden/test_t1.py` (2 tests: non-object line is
  reported, valid event still verifies).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 35.4 s, gate 42.7 s; model calls 1, edit steps 2,
  `diff_lines: 0`.
- Trace: baseline `1 failed, 1 passed` as pre-registered. The plan request
  failed with `[WinError 10054]` (connection forcibly closed by the remote
  host); the edit and the repair request failed the same way, no region block
  was applied, and the hidden test stayed at `1 failed, 1 passed`.
- Failure mode: infrastructure (endpoint connection reset), not a model
  reasoning verdict. Under the protocol the gate is still consumed.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix (report a non-object line as a
  verification error and continue) was applied to
  `src/atomzero/memory_ledger.py`, and regression test
  `test_memory_ledger_verify_reports_non_object_line` was added to
  `tests/test_real_issue_regressions.py`.
- Real-issue tally after v129: **66/107** (v128 66/106, v129 0/1).

Artifacts: `data/cava_selfmaint_v129/results/`.
