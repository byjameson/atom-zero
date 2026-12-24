# RESULT: Cava Agent self-maintenance gate v452 - 1/1 PASS

Status 2026-12-24: v452 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates39`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit wrapped the `int(token)` conversion in `_number()` with `try/except (ValueError, TypeError)` returning `None`, and all 12 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `e35e92f3` (package commit `7433f1f4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/instruction_verifier.py:_number:lines:55:58`.
  Contract: unconvertible digit tokens (huge digit runs, superscript/mixed digit-like tokens) must return None from `_number()` so count parsing treats them as absent; ordinary digits, number words, Unicode decimal digits, counts/lists/limits and select_answer controls stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v452/hidden/test_t1.py` (base 7 failed/5 passed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates39` / `golden-matrix-51` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 74.6 s; model calls 2, edit steps 1, errors `[]`,
  diff_lines 16.
- Model diff: `try: return int(token) except (ValueError, TypeError): return None`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/instruction_verifier.py`
  (`try: return int(token) except (ValueError, OverflowError): return None`);
  hidden tests placed in new separate file
  `tests/test_instruction_verifier_number_oversized_digit_token.py`.
- Targeted tests: instruction_verifier/verifier_pipeline group (6 existing +
  12 hidden) **160 passed**.
- Real-issue tally after v452: **205/427**.

Artifacts: `data/cava_selfmaint_v452/results/`; session summary `tmp/unattended_v452_455.json` (2/4 PASS, wall 427.9 s, stopped_reason `completed`).
