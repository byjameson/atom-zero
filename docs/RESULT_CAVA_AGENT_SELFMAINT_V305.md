# RESULT: Cava Agent self-maintenance gate v305 - 1/1 PASS

Status 2026-12-22: v305 **passed 1/1** in the bounded unattended session; the single model edit fixed the targeted defect and all 10 hidden tests passed on the first attempt with no repair round. The skill packages are on Lium RTX 4090
(same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to
`http://127.0.0.1:18001/generate`). No capability claim follows.

- Base commit: `e2ccb7e8` (package commit `eb70aead`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed, 2 passed; reference hidden 10 passed).
- Selector: `--replace-region src/atomzero/doctor.py:check_port:lines:202:202`. Contract: task `doctor_check_port_invalid_port`.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v305/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 67.2 s; wall 89.1 s; model calls
  2, edit steps 1, `diff_lines: 18`,
  errors `[]`.
- Trace: Model edit added integer range validation and caught `(OSError, OverflowError, TypeError, ValueError)` inside `check_port` (diff_lines 18); all 10 hidden tests passed on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: `src/atomzero/doctor.py` `check_port` validates non-bool integer ports in 0..65535 before bind and catches `(OSError, OverflowError)`/invalid-port errors, returning the existing fail `Check`; hidden tests placed in NEW separate file `tests/test_doctor_check_port_invalid_port.py`.
- Targeted tests: tests/test_doctor.py tests/test_doctor_check_port_invalid_port.py **25 passed** (15 prior + 10 hidden).
- Real-issue tally after v305: **138/283** (v304 137/282, v305 1/1 pass).

Artifacts: `data/cava_selfmaint_v305/results/`.
