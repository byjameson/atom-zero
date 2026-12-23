# RESULT: Cava Agent self-maintenance gate v419 - 1/1 FAIL

Status 2026-12-23: v419 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `ValueError: empty region block`; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `abdbfd72` (package commit `ec9482b1`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/instruction_repair.py:_sentence_count:lines:88:89`.
  Contract: `_sentence_count()` must not treat punctuation inside decimals/URLs as sentence ends so counts match sentence-check behavior and already-valid candidates are not repaired; closing-quote truncation, standard sentence truncation, empty input and existing controls stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v419/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates30` / `brave-orbit-c0` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 87.9 s; wall 109.1 s; model calls 3, edit steps 2, errors `["ValueError: empty region block", "ValueError: empty region block"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/instruction_repair.py` (`_sentence_count` uses sentence-boundary regex with closing quotes + whitespace/end lookahead); hidden tests placed in
  new separate file `tests/test_instruction_repair_sentence_count_decimal_url.py`.
- Targeted tests: `tests/test_instruction_repair*.py`, `test_instruction_check_number_only_negative_integer.py` **87 passed** (existing + 12 hidden).
- Real-issue tally after v419: **191/397**.

Artifacts: `data/cava_selfmaint_v419/results/`; session summary `tmp/unattended_v416_419.json` (stopped_reason `completed`, wall 500.1 s).
