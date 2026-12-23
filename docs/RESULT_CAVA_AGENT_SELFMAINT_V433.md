# RESULT: Cava Agent self-maintenance gate v433 - 1/1 PASS

Status 2026-12-24: v433 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates34`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model accepted an edit adding `OverflowError` handling to `_int_value()` (it also converted via `int(float(value))`), and all 12 hidden tests passed. Recorded honestly; task consumed, never reused. The product receives the pre-registered reference fix (which keeps `int(value)` and only adds `OverflowError` to preserve large-integer exactness).

- Base commit: `7993d5ee` (package commit `c6cb9dc4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/instruction_repair.py:_int_value:lines:144:150`.
  Contract: overflowing `_int_value()` values must return `None` and leave `repair_candidates()` candidates unchanged; valid integer, numeric-string, float truncation, bool and nan handling stays unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v433/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates34` / `cosmic-wolf-c7` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 81.3 s; gate wall 118.8 s; model calls 2, edit steps 1, errors `[]`, diff_lines 15.
- Model diff: `return int(value)` -> `return int(float(value))` and except tuple
  `(TypeError, ValueError, OverflowError)`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/instruction_repair.py`
  (`_int_value` catches `OverflowError` and keeps exact `int(value)`); hidden tests placed in
  new separate file `tests/test_instruction_repair_int_value_overflow.py`.
- Targeted tests: instruction_repair/instruction_check/instruction_verifier suites **216 passed** (broader pattern group including 12 hidden; mirror targeted subset 190 + 12).
- Real-issue tally after v433: **194/410**.

Artifacts: `data/cava_selfmaint_v433/results/`; session summary `tmp/unattended_v432_435.json`.
