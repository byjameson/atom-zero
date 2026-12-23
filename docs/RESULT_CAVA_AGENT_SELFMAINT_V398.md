# RESULT: Cava Agent self-maintenance gate v398 - 1/1 PASS

Status 2026-12-23: v398 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model replaced the single-line `_task_list_label` status check with the null/empty-normalizing form; its 13-line diff matches the reference fix.

- Base commit: `69fd98de` (package commit `7295380a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/briefing.py:_task_list_label:lines:141:141`.
  Contract: `_task_list_label()` must normalize missing/null/empty task status to `open` and render `, overdue` consistently with the rest of `briefing.py`.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v398/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates25` / `eager-eagle-78` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 57.8 s; wall 86.7 s; model calls 2, edit steps 1, errors `[]`, diff_lines 13.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: same change applied to `src/atomzero/briefing.py`
  (`is_open = str(task.get("status", "open") or "open") == "open"`); hidden tests placed in
  new separate file `tests/test_briefing_task_list_label_null_status_overdue.py`.
- Targeted tests: `tests/test_briefing*.py` **90 passed** (existing + 11 hidden).
- Real-issue tally after v398: **184/376**.

Artifacts: `data/cava_selfmaint_v398/results/`; session summary `tmp/unattended_v396_399.json` (stopped_reason `completed`, wall 430.7 s).
