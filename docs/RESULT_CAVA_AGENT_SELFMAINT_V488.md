# RESULT: Cava Agent self-maintenance gate v488 - 0/1 FAIL

Status 2026-12-24: v488 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates48`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model omitted the bool exclusion (`True` is an `int` > 0 and rendered as `(p. True)`), accepted non-ASCII digits through `.isdigit()` (`"²"` raised `int()` ValueError, `"٢"` rendered `(p. 2)`), and the repair produced an invalid-syntax region block, so hidden tests failed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `a80bbf1f` (package commit `0f1e6951`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/doc_memory.py:format_citation:lines:579:581`.
  Contract: only positive ints (excluding bool) and ASCII decimal digit strings
  (whitespace-stripped, normalized to int) render `(p. N)`; invalid values
  (None, empty, bool, 0, negative, floats, non-ASCII digits, objects,
  non-digit strings) are omitted; source_url precedence, section labels and
  input immutability unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v488/hidden/test_t1.py` (base 5 passed/7 failed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates48` / `cosmic-wolf-08` (node lunar-wolf-1d,
  94.70.140.195:20100, RTX 4090), SSH port-forward
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 92.2 s (gate 115.1 s); model calls 3, edit steps 2, errors
  `["ValueError: region block does not parse: invalid syntax (<unknown>, line 1)"]`,
  diff_lines 16.
- Model diff: `if isinstance(page, int) and page > 0: ... elif isinstance(page,
  str) and page.strip().isdigit() and int(page.strip()) > 0: ...` (no bool
  guard, no ASCII-digit guard).
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/doc_memory.py`; hidden
  tests placed in new separate file
  `tests/test_doc_memory_format_citation_invalid_page.py`.
- Targeted tests (main, fix sonrası): doc_memory pattern group **175 passed**;
  combined audit82 targeted group **576 passed in 33.78s**.
- Real-issue tally after v488: **223/463**.

Artifacts: `data/cava_selfmaint_v488/results/`; session summary `tmp/unattended_v488_491.json` (1/4 PASS, wall 397.4 s, stopped_reason `completed`).
