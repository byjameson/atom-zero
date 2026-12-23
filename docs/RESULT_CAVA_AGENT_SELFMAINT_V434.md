# RESULT: Cava Agent self-maintenance gate v434 - 0/1 FAIL

Status 2026-12-24: v434 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates34`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model's first edit converted `max_items` with `int(max_items)` before checking `isinstance(max_items, bool)`/positivity, so bool/float/string values were still accepted after coercion; hidden tests failed and the repair attempt was rejected with `ValueError: edit produced no change`. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `7993d5ee` (package commit `c6cb9dc4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/memory_extractor.py:MemoryExtractor.__init__:lines:112:113`.
  Contract: `max_items` must be a positive non-bool integer (`ValueError` otherwise, including float/string/None/non-finite); valid positive limits, prompt formatting, `propose()` cap and direct `parse_proposals(max_items=...)` behavior stay unchanged.
- Hidden tests: 14 collected tests in `data/cava_selfmaint_v434/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates34` / `cosmic-wolf-c7` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 126.8 s; gate wall 171.3 s; model calls 3, edit steps 2, errors `["ValueError: edit produced no change"]`, diff_lines 19.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/memory_extractor.py`
  (`max_items` validated as positive non-bool int before assignment; else `ValueError("max_items must be a positive integer")`); hidden tests placed in
  new separate file `tests/test_memory_extractor_init_max_items_validation.py`.
- Targeted tests: memory_extractor suites **57 passed** (existing + 14 hidden).
- Real-issue tally after v434: **194/411**.

Artifacts: `data/cava_selfmaint_v434/results/`; session summary `tmp/unattended_v432_435.json`.
