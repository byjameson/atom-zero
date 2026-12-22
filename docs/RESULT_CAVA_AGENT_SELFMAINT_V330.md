# RESULT: Cava Agent self-maintenance gate v330 - 0/1 FAIL

Status 2026-12-22: v330 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The model edit improved some hidden
tests but not all; repair emitted an invalid-syntax region. The real reference
fix is applied to the product. No capability claim follows.

- Base commit: `b753a06d` (package commit `5d9f6813`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed, 9 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/instruction_verifier.py:_parse_starts_with:lines:258:268`.
  Contract: task `instruction_verifier_starts_with_multiple_quotes`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v330/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates6` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 79.6 s; wall 102.9 s; model calls 3, edit steps 2,
  `diff_lines: 30`, errors `['ValueError: region block does not parse: invalid
  syntax (<unknown>, line 1)']`.
- Trace: first model edit improved hidden to 12 passed / 3 failed (baseline 9
  passed / 6 failed); repair emitted invalid syntax; final hidden 12 passed /
  3 failed.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/instruction_verifier.py`;
  hidden tests placed in NEW separate file
  `tests/test_instruction_verifier_starts_with_multiple_quotes.py`.
- Targeted tests: `tests/test_instruction_single_json_key.py
  tests/test_instruction_repair.py tests/test_verifier_pipeline.py
  tests/test_instruction_verifier_starts_with_multiple_quotes.py` **88 passed**
  (73 prior + 15 hidden).
- Real-issue tally after v330: **152/308** (v329 152/307, v330 0/1 fail).

Artifacts: `data/cava_selfmaint_v330/results/`.
