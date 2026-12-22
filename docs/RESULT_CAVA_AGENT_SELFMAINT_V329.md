# RESULT: Cava Agent self-maintenance gate v329 - 0/1 FAIL

Status 2026-12-22: v329 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). Both model/repair attempts produced no
change (`edit produced no change`); hidden tests stayed at baseline. The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `b753a06d` (package commit `5d9f6813`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed, 8 passed;
  reference hidden 14 passed).
- Selector: `--replace-region src/atomzero/research_queue.py:ResearchQueue.stats:lines:207:212`.
  Contract: task `research_queue_stats_total_status_collision`.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v329/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates6` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 57.7 s; wall 77.4 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `['ValueError: edit produced no change',
  'ValueError: edit produced no change']`.
- Trace: baseline 8 passed / 6 failed; both model and repair produced no change;
  final hidden remained 8 passed / 6 failed.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/research_queue.py`;
  hidden tests placed in NEW separate file
  `tests/test_research_queue_stats_total_status_collision.py`.
- Targeted tests: `tests/test_research_queue.py
  tests/test_research_queue_stats_total_status_collision.py` **36 passed** (22
  prior + 14 hidden).
- Real-issue tally after v329: **152/307** (v328 152/306, v329 0/1 fail).

Artifacts: `data/cava_selfmaint_v329/results/`.
