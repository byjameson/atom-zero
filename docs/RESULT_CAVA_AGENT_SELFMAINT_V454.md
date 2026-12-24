# RESULT: Cava Agent self-maintenance gate v454 - 0/1 FAIL

Status 2026-12-24: v454 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates39`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The first model edit restructured `_curriculum_command()` incorrectly (it dropped the `isinstance(template, str)` branch and moved placeholder formatting into the `else` arm), so the hidden tests failed; the repair attempt was rejected with `ValueError: edit produced no change` (diff_lines 25 from the faulty first edit). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `e35e92f3` (package commit `7433f1f4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/self_improve.py:_curriculum_command:lines:194:197`.
  Contract: unmatched-quote shell templates must raise `RunnerError` and produce `status='error'`, `reasons=['command_invalid']`, `returncode=None` blocks; valid shlex/list templates, placeholder format errors, empty templates and normal block behavior stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v454/hidden/test_t1.py` (base 5 failed/6 passed; fixed 11 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates39` / `golden-matrix-51` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 80.9 s; model calls 3, edit steps 2, errors
  `["ValueError: edit produced no change"]`, diff_lines 25.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/self_improve.py`
  (wrap `shlex.split(template, posix=False)` in `try/except ValueError` raising
  `RunnerError("invalid adapter curriculum command template: ...")`); hidden
  tests placed in new separate file
  `tests/test_self_improve_curriculum_command_unmatched_quote.py`.
- Targeted tests: self_improve/curriculum_runner group (4 existing + 11 hidden)
  **82 passed**.
- Real-issue tally after v454: **205/429**.

Artifacts: `data/cava_selfmaint_v454/results/`; session summary `tmp/unattended_v452_455.json` (2/4 PASS, wall 427.9 s, stopped_reason `completed`).
