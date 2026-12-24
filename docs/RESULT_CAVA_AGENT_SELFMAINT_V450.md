# RESULT: Cava Agent self-maintenance gate v450 - 1/1 PASS

Status 2026-12-24: v450 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates38`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit wrapped the token `int()` conversion in `_pytest_counts()` with `try/except ValueError` returning `None`, and all 10 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `72466c59` (package commit `2d8e0197`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/scoreboard.py:_pytest_counts:lines:94:95`.
  Contract: oversized digit tokens (with or without commas) must return `None` from `_pytest_counts()` so malformed lines are skipped / parsed with the documented `no pytest totals found in output` error; valid summaries, thousands separators, last-line selection and non-string errors stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v450/hidden/test_t1.py` (base 5 failed/5 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates38` / `brave-orbit-45` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 76.0 s; model calls 2, edit steps 1, errors `[]`,
  diff_lines 18.
- Model diff: `try: numeric_value = int(str(number).replace(",", "")) except (ValueError, TypeError): return None`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/scoreboard.py`
  (`try: value = int(str(number).replace(",", "")) except ValueError: return None`);
  hidden tests placed in new separate file
  `tests/test_scoreboard_pytest_counts_oversized_digit_token.py`.
- Targeted tests: scoreboard pattern group (5 existing + 10 hidden)
  **111 passed**.
- Real-issue tally after v450: **204/425**.

Artifacts: `data/cava_selfmaint_v450/results/`; session summary `tmp/unattended_v448_451.json`.
