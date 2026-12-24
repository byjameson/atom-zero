# RESULT: Cava Agent self-maintenance gate v482 - 1/1 PASS

Status 2026-12-24: v482 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates46`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit wrapped `_arithmetic(low)` in `try/except (ValueError, OverflowError)` setting `value = None`, and all 11 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `2391250d` (package commit `3d6ffafc`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/instruction_verifier.py:_parse_number_only:lines:518:518`.
  Contract: huge arithmetic operands must return None without leaking
  ValueError/OverflowError from _parse_number_only, parse_check or
  select_answer; normal arithmetic, 100-digit operands under the limit,
  select_answer controls and non-cued prompts stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v482/hidden/test_t1.py` (base 6 failed/5 passed; fixed 11 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates46` / `brave-matrix-a3` (RTX 4090, $0.27/h),
  SSH port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 54.3 s (session wall 83.1 s); model calls 2, edit steps 1,
  errors `[]`, diff_lines 16.
- Model diff: `try: value = _arithmetic(low) except (ValueError,
  OverflowError): value = None`; following `if value is None: return None`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/instruction_verifier.py`
  (`try: value = _arithmetic(low) except (ValueError, OverflowError): return
  None`); hidden tests placed in new separate file
  `tests/test_instruction_verifier_parse_number_huge_digits.py`.
- Targeted tests (main, fix sonrası): instruction_verifier+repair pattern group
  **249 passed** (combined audit80 targeted group 747 passed in 71.23s).
- Real-issue tally after v482: **220/457**.

Artifacts: `data/cava_selfmaint_v482/results/`; session summary `tmp/unattended_v480_483.json` (2/4 PASS, wall 481.9 s, stopped_reason `completed`).
