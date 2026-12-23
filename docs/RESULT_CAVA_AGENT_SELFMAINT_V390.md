# RESULT: Cava Agent self-maintenance gate v390 - 1/1 PASS

Status 2026-12-23: v390 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `726700d2` (package commit `08160be6`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/briefing.py:_task_due_label:lines:93:94`.
  Contract: `briefing_task_due_label_null_status_overdue` — elsewhere in `briefing.py` a missing/null/empty status is treated as `"open"`; the due label used in task search and briefing text views must use the same normalization for the ` [overdue]` marker.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v390/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates23` / `noble-raven-9a` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 75.9 s; wall 120.9 s; model calls 2, edit steps 1, errors `[]`, diff_lines 13.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/briefing.py`; hidden tests placed in
  NEW separate file `tests/test_briefing_task_due_label_null_status_overdue.py`.
- Targeted tests: `tests/test_briefing*.py` **79 passed** (existing + 10 hidden).
- Real-issue tally after v390: **182/368**.

Artifacts: `data/cava_selfmaint_v390/results/`.
