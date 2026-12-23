# RESULT: Cava Agent self-maintenance gate v372 - 1/1 PASS

Status 2026-12-23: v372 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to `http://127.0.0.1:18001/generate`). The first edit handled non-finite task IDs and all 8 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `bf076d37` (package commit `c94c1b5a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/briefing.py:sort_tasks:lines:167:170`. Contract: `briefing_sort_tasks_infinite_id_overflow`.
- Hidden tests: 8 collected tests in `data/cava_selfmaint_v372/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates19` / `zesty-eagle-2a` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 92.1 s; wall 141.7 s; model calls 2,
  edit steps 1, errors `[]`.
- Trace: baseline 4 failed / 4 passed; first edit (diff_lines 13) added OverflowError to the task ID conversion except tuple and passed 8/8 in one round.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/briefing.py`; hidden tests placed in
  NEW separate file `tests/test_briefing_sort_tasks_infinite_id_overflow.py`.
- Targeted tests: `tests/test_briefing*.py` **69 passed** (existing + 8 hidden).
- Real-issue tally after v372: **173/350**.

Artifacts: `data/cava_selfmaint_v372/results/`.
