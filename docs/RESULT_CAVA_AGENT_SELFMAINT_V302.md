# RESULT: Cava Agent self-maintenance gate v302 - 1/1 PASS

Status 2026-12-22: v302 **passed 1/1** in the bounded unattended session on the
Lium RTX 4090 endpoint (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server,
SSH port-forwarded to `http://127.0.0.1:18001/generate`). The single model edit
fixed the targeted defect and all 14 hidden tests passed on the first attempt
with no repair round. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `804f59c6`; `gate_loop --validate` reported `verdict: ok`
  before the run (base hidden failed, reference hidden 14 passed, selector resolved).
- Selector: `--replace-region src/atomzero/copy_tool.py:_decode_value:lines:193:197`. Contract: task `copy_tool_malformed_quoted_value`.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v302/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 58.6 s; wall 79.9 s; model calls 2, edit steps 1, `diff_lines: 32`,
  errors `[]`.
- Trace: baseline failed; plan; one `replace_region` edit (`_decode_value` now scans quoted values for the matching unescaped closing quote and requires it to be the final character, raising ValueError for unescaped interior quotes and trailing characters instead of folding them into the value.).
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: Reference fix applied to `src/atomzero/copy_tool.py`; hidden tests placed in NEW separate file `tests/test_copy_tool_malformed_quoted_value.py`.
- Targeted tests: tests/test_copy_tool.py tests/test_copy_tool_json_constants.py tests/test_copy_tool_malformed_quoted_value.py **58 passed** (44 prior + 14 hidden).
- Real-issue tally after v302: **136/280** (v301 135/279, v302 1/1 pass).

Artifacts: `data/cava_selfmaint_v302/results/`.
