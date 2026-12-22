# RESULT: Cava Agent self-maintenance gate v315 - 0/1 FAIL

Status 2026-12-22: v315 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The model edit added URL host/port
validation but left hidden failures; repair produced no change. The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `01a19830` (package commit `cbf79e34`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed, 7 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/teacher_provider.py:TeacherProvider.__init__:lines:40:52`.
  Contract: task `teacher_provider_malformed_url`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v315/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates2` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 78.5 s; wall 113.1 s; model calls 3, edit steps 2,
  `diff_lines: 22`, errors `['ValueError: edit produced no change']`.
- Trace: model edit added try/except URL validation with port range/whitespace
  checks (diff_lines 22), but final hidden was 9 passed / 6 failed (baseline
  7 passed / 8 failed); repair edit produced no change.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/teacher_provider.py`
  (URL parse/hostname/port validation inside try/except raising
  TeacherProviderError, rejecting bad ports/whitespace); hidden tests placed in
  NEW separate file `tests/test_teacher_provider_malformed_url.py`.
- Targeted tests: `tests/test_teacher_provider.py
  tests/test_teacher_provider_malformed_url.py` **20 passed** (5 prior + 15
  hidden).
- Real-issue tally after v315: **145/293** (v314 145/292, v315 0/1 fail).

Artifacts: `data/cava_selfmaint_v315/results/`.
