# RESULT: Cava Agent self-maintenance gate v366 - 1/1 PASS

Status 2026-12-23: v366 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit guarded unhashable reason codes and all 9 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `a38a1326` (package commit `b6991613`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/teacher_verification.py:_validated_result:lines:224:224`. Contract: `teacher_verification_reason_code_unhashable`.
- Hidden tests: 9 collected tests in `data/cava_selfmaint_v366/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates17` / `eager-wolf-2f` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 61.7 s; wall 94.3 s; model calls 2,
  edit steps 1, errors `[]`.
- Trace: baseline 3 failed / 6 passed; first edit (diff_lines 14) guarded the reason-code membership test with a string type check and passed 9/9 in one round.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/teacher_verification.py`; hidden tests placed in
  NEW separate file `tests/test_teacher_verification_reason_code_unhashable.py`.
- Targeted tests: `tests/test_teacher_verification*.py` **67 passed** (existing + 9 hidden).
- Real-issue tally after v366: **170/344**.

Artifacts: `data/cava_selfmaint_v366/results/`.
