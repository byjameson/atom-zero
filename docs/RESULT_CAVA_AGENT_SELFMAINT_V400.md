# RESULT: Cava Agent self-maintenance gate v400 - 1/1 FAIL

Status 2026-12-23: v400 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `ValueError: lines region outside function _page_row: lines:57:66` because the pre-registered region included the function definition line; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `dbc1a90f` (package commit `8aa7a0d8`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/research_queue.py:_page_row:lines:57:66`.
  Contract: `_page_row()` must normalize `chunks` to a non-negative integer: non-finite numbers (inf/-inf/NaN), booleans and non-numeric values count as 0, negative counts clamp to 0, valid counts keep their current conversion, and page source/title/preview handling is unchanged.
- Hidden tests: 15 collected tests in `data/cava_selfmaint_v400/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates26` / `brave-hawk-7a` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 82.8 s; wall 105.2 s; model calls 3, edit steps 2, errors `["ValueError: lines region outside function _page_row: lines:57:66", "ValueError: lines region outside function _page_row: lines:57:66"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/research_queue.py` (`_page_row` normalizes bool/non-finite/negative chunks to a non-negative integer and catches OverflowError); hidden tests placed in
  new separate file `tests/test_research_queue_page_row_nonfinite_chunks.py`.
- Targeted tests: `tests/test_research_queue*.py`, `test_research_worker.py`, `test_real_issue_regressions.py` **205 passed** (existing + 15 hidden).
- Real-issue tally after v400: **184/378**.

Artifacts: `data/cava_selfmaint_v400/results/`; session summary `tmp/unattended_v400_403.json` (stopped_reason `too-many-failures`, wall 394.8 s).
