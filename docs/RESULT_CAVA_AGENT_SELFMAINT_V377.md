# RESULT: Cava Agent self-maintenance gate v377 - 1/1 PASS

Status 2026-12-23: v377 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit handled non-finite counts and all 7 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `27543f01` (package commit `1e4d9f32`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/hungry.py:teacher_questions:lines:68:71`. Contract: `hungry_teacher_questions_nonfinite_count_overflow`.
- Hidden tests: 7 collected tests in `data/cava_selfmaint_v377/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates20` / `zesty-lion-eb` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 63.7 s; wall 98.4 s; model calls 2,
  edit steps 1, errors `[]`.
- Trace: baseline 4 failed / 3 passed; first edit (diff_lines 13) added OverflowError to the count conversion except tuple and passed 7/7 in one round.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/hungry.py`; hidden tests placed in
  NEW separate file `tests/test_hungry_teacher_questions_nonfinite_count_overflow.py`.
- Targeted tests: `tests/test_hungry*.py` **26 passed** (existing + 7 hidden).
- Real-issue tally after v377: **176/355**.

Artifacts: `data/cava_selfmaint_v377/results/`.
