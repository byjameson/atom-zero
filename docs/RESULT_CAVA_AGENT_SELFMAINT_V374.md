# RESULT: Cava Agent self-maintenance gate v374 - 1/1 PASS

Status 2026-12-23: v374 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit handled non-finite limits and all 10 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `bf076d37` (package commit `c94c1b5a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/research_queue.py:ResearchQueue.run_approved:lines:256:259`. Contract: `research_queue_run_approved_infinite_limit_overflow`.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v374/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates19` / `zesty-eagle-2a` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 62.0 s; wall 92.8 s; model calls 2,
  edit steps 1, errors `[]`.
- Trace: baseline 3 failed / 7 passed; first edit (diff_lines 13) added OverflowError to the limit conversion except tuple and passed 10/10 in one round.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/research_queue.py`; hidden tests placed in
  NEW separate file `tests/test_research_queue_run_approved_infinite_limit_overflow.py`.
- Targeted tests: `tests/test_research_queue*.py` **56 passed** (existing + 10 hidden).
- Real-issue tally after v374: **175/352**.

Artifacts: `data/cava_selfmaint_v374/results/`.
