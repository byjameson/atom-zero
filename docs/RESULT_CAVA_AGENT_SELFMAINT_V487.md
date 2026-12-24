# RESULT: Cava Agent self-maintenance gate v487 - 0/1 FAIL

Status 2026-12-24: v487 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates47`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). Both model edit attempts were rejected with `ValueError: empty region block` (diff_lines 0), so the diff_blocks inputs remained unvalidated and hidden tests failed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `a3062f86` (package commit `e1daa2e7`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/version_diff.py:diff_blocks:lines:47:48`.
  Contract: non-list/non-sequence inputs and lists/tuples containing non-strings
  must raise ValueError; valid list/tuple string blocks keep the same
  added/removed/changed/unchanged/similarity output.
- Hidden tests: 9 collected tests in `data/cava_selfmaint_v487/hidden/test_t1.py` (base 4 failed/5 passed; fixed 9 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates47` / `gentle-hawk-ae` (node eager-hawk-2d,
  105.30.48.146:20010, RTX 4090), SSH port-forward
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 82.4 s (session wall 107.0 s); model calls 3, edit steps 2,
  errors `["ValueError: empty region block", "ValueError: empty region block"]`,
  diff_lines 0.
- Model diff: none (empty region blocks rejected twice).
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/version_diff.py`
  (require list/tuple of str items, else ValueError); hidden tests placed in
  new separate file `tests/test_version_diff_diff_blocks_input_types.py`.
- Targeted tests (main, fix sonrası): version_diff pattern group **39 passed**
  (combined audit81 targeted group 417 passed in 29.00s).
- Real-issue tally after v487: **223/462**.

Artifacts: `data/cava_selfmaint_v487/results/`; session summary `tmp/unattended_v484_487.json` (2/4 PASS, wall 425.6 s, stopped_reason `completed`).
