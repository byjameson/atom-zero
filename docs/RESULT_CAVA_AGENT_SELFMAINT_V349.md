# RESULT: Cava Agent self-maintenance gate v349 - 1/1 PASS

Status 2026-12-23: v349 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to `http://127.0.0.1:18001/generate`). The first edit fixed `_normalize_pairs` (16 diff lines, `raw_key`/`raw_value` None checks) and all 13 hidden tests passed in the first round. The reference fix is applied to the product; no capability claim follows.

- Base commit: `e3520763` (package commit `e87a7c16`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4-10 failed, reference
  hidden passed).
- Selector: `--replace-region src/atomzero/copy_tool.py:_normalize_pairs:lines:340:361`. Contract: `copy_tool_normalize_pairs_none_key_value`.
- Hidden tests: 13 collected tests in
  `data/cava_selfmaint_v349/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates14` / `brave-eagle-87` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 78.9 s; wall 105.9 s; model calls 2, edit steps 1,
  errors `[]`.
- Trace: baseline 10 failed / 3 passed; first edit (diff_lines 18) added None checks for missing key/value; edit tests 13 passed / 0 failed.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/copy_tool.py`;
  hidden tests placed in NEW separate file `tests/test_copy_tool_normalize_pairs_none_key_value.py`.
- Targeted tests: `tests/test_copy_tool.py tests/test_copy_tool_normalize_pairs_none_key_value.py` **47 passed** (34 prior + 13 hidden).
- Real-issue tally after v349: **160/327**.

Artifacts: `data/cava_selfmaint_v349/results/`.
