# RESULT: Cava Agent self-maintenance gate v387 - 1/1 PASS

Status 2026-12-23: v387 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `5ac01406` (package commit `94ed0d65`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/instruction_check.py:check_reply:lines:166:170`.
  Contract: `instruction_check_number_only_negative_integer_rejected` — the `number_only` checker accepts a bare integer matching the parsed value, including a leading minus sign, because parser/repair can produce negative values (e.g. `"Subtract 7 from 3"` -> `-4`, repair emits `"-4"`).
- Hidden tests: 15 collected tests in `data/cava_selfmaint_v387/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates22` / `golden-raven-ba` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 66.9 s; wall 106.5 s; model calls 2, edit steps 1, errors `[]`, diff_lines 17.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/instruction_check.py`; hidden tests placed in
  NEW separate file `tests/test_instruction_check_number_only_negative_integer.py`.
- Targeted tests: `tests/test_instruction_check*.py` **29 passed** (existing + 15 hidden).
- Real-issue tally after v387: **180/365**.

Artifacts: `data/cava_selfmaint_v387/results/`.
