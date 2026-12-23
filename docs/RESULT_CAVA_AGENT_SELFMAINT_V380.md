# RESULT: Cava Agent self-maintenance gate v380 - 1/1 PASS

Status 2026-12-23: v380 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to `http://127.0.0.1:18001/generate`). The first edit handled non-finite limits and all 7 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `6efe6f2a` (package commit `1beaf13d`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/timeline.py:extract_timeline:lines:53:56`. Contract: `timeline_extract_timeline_nonfinite_limit_overflow`.
- Hidden tests: 7 collected tests in `data/cava_selfmaint_v380/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates21` / `eager-shark-bf` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 65.1 s; wall 95.1 s; model calls 2,
  edit steps 1, errors `[]`.
- Trace: baseline 3 failed / 4 passed; first edit (diff_lines 13) added OverflowError to the limit conversion except tuple and passed 7/7 in one round.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/timeline.py`; hidden tests placed in
  NEW separate file `tests/test_timeline_extract_timeline_nonfinite_limit_overflow.py`.
- Targeted tests: `tests/test_timeline*.py` **18 passed** (existing + 7 hidden).
- Real-issue tally after v380: **177/358**.

Artifacts: `data/cava_selfmaint_v380/results/`.
