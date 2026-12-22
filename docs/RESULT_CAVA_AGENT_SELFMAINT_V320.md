# RESULT: Cava Agent self-maintenance gate v320 - 1/1 PASS

Status 2026-12-22: v320 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 15 hidden tests passed on the first attempt with no repair
round. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `b2a4d34e` (package commit `ea381203`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed, 9 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/tool_registry.py:ToolRegistry.from_dir:lines:85:89`.
  Contract: task `tool_registry_from_dir_decode_error`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v320/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates3` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 59.8 s; wall 89.1 s; model calls 2, edit steps 1,
  `diff_lines: 13`, errors `[]`.
- Trace: model edit added `UnicodeDecodeError` to the JSON read except tuple
  (diff_lines 13); all 15 hidden tests passed on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/tool_registry.py`;
  hidden tests placed in NEW separate file
  `tests/test_tool_registry_from_dir_decode_error.py`.
- Targeted tests: `tests/test_tool_registry.py
  tests/test_tool_registry_from_dir_decode_error.py` **36 passed** (21 prior +
  15 hidden).
- Real-issue tally after v320: **149/298** (v319 148/297, v320 1/1 pass).

Artifacts: `data/cava_selfmaint_v320/results/`.
