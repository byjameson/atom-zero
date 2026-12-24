# RESULT: Cava Agent self-maintenance gate v495 - 0/1 FAIL

Status 2026-12-24: v495 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates49`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit called `self._commit_heading()`, a method that does not exist on `_HTMLBlocks`, so unclosed-heading inputs raised AttributeError and hidden tests regressed from base 5 passed/7 failed to 3 passed/9 failed; the repair returned an identical body (`edit produced no change`). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `1fdb5deb` (package commit `cdc791ab`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/doc_ingest.py:_HTMLBlocks.finish:lines:154:158`.
  Contract: at EOF an unclosed heading is normalized and committed as
  `_section` (heading-only HTML yields a block and extracts without
  DocumentExtractError); closed headings, paragraphs, titles, skipped
  elements, whitespace-only/empty inputs and trailing-heading behavior stay
  unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v495/hidden/test_t1.py` (base 5 passed/7 failed; final 3 passed/9 failed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates49` / `noble-fox-9c` (node zesty-raven-1c,
  91.224.44.223:40500, RTX 4090), SSH port-forward
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 84.3 s (gate 111.5 s); model calls 3, edit steps 2, errors
  `["ValueError: edit produced no change"]`, diff_lines 13.
- Model diff: added `if self._heading_parts: self._commit_heading()` inside
  `finish()`; `_commit_heading` is not defined anywhere in the class/module
  (AttributeError at runtime); repair no change.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/doc_ingest.py` (inline
  heading normalization/commit in `finish()`); hidden tests placed in new
  separate file
  `tests/test_doc_ingest_html_blocks_finish_unclosed_heading.py`.
- Targeted tests (main, fix sonrası): doc_ingest pattern group **66 passed**;
  combined audit83 targeted group **375 passed in 99.23s**.
- Real-issue tally after v495: **227/470**.

Artifacts: `data/cava_selfmaint_v495/results/`; session summary `tmp/unattended_v492_495.json` (3/4 PASS, wall 428.8 s, stopped_reason `completed`).
