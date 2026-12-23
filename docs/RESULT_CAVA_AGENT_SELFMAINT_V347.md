# RESULT: Cava Agent self-maintenance gate v347 - 1/1 PASS

Status 2026-12-23: v347 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The first model edit was rejected with a
region parse error; the repair edit normalized `status` as a string
(`status = str(task.get("status", "open") or "open")`) and all 10 hidden tests
passed. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `2c888caf` (package commit `d1a3e837`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed, 6 passed;
  reference hidden 10 passed).
- Selector: `--replace-region src/atomzero/briefing.py:_task_overdue:lines:257:259`.
  Contract: task `briefing_task_overdue_null_status`.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v347/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates13` / `cosmic-wolf-f8` (RTX 4090, noble-fox-76),
  SSH-forwarded `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 97.5 s; wall 133.1 s; model calls 3, edit steps 1,
  `diff_lines: 14`, errors `['ValueError: region block does not parse: invalid
  syntax (<unknown>, line 1)']` (first edit), repair round passed.
- Trace: baseline 6 passed / 4 failed; first edit rejected (parse error);
  repair edit added `status = str(task.get("status", "open") or "open")` and
  used `status == "open"` (diff_lines 14); repair tests 10 passed / 0 failed.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/briefing.py`; hidden
  tests placed in NEW separate file
  `tests/test_briefing_task_overdue_null_status.py`.
- Targeted tests: `tests/test_briefing.py
  tests/test_briefing_set_task_priority_id_overflow.py
  tests/test_briefing_task_overdue_null_status.py` **60 passed**
  (50 prior + 10 hidden).
- Real-issue tally after v347: **158/325** (v346 157/324, v347 1/1 pass).

Artifacts: `data/cava_selfmaint_v347/results/`.
