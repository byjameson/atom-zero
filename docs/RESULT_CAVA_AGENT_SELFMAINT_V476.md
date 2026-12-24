# RESULT: Cava Agent self-maintenance gate v476 - 1/1 PASS

Status 2026-12-24: v476 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates45`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit moved the `self._skip` early return before the title/heading/buffer dispatch, and all 10 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `d6c853f5` (package commit `a92e5ffe`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/doc_ingest.py:_HTMLBlocks.handle_data:lines:144:151`.
  Contract: skipped-tag text (script/style/noscript/svg) must never leak into
  `<title>` (title `Goodevil()End` -> `GoodEnd`); plain titles/entities, body
  skip regions, headings/sections and inline markup extraction stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v476/hidden/test_t1.py` (base 5 failed/5 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates45` / `eager-eagle-e4` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 68.6 s (session wall 91.0 s); model calls 2, edit steps 1,
  errors `[]`, diff_lines 18.
- Model diff: `if self._skip: return` first, then `elif self._in_title:
  self.title += data`, heading/buffer dispatch unchanged.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/doc_ingest.py`
  (`if self._skip: return` before `if self._in_title`); hidden tests placed
  in new separate file
  `tests/test_doc_ingest_html_handle_data_skip_title_leak.py`.
- Targeted tests (main, fix sonrası): doc_ingest pattern group (3 existing + hidden)
  **54 passed** (combined audit79 targeted group 386 passed in 39.88s).
- Real-issue tally after v476: **218/451**.

Artifacts: `data/cava_selfmaint_v476/results/`; session summary `tmp/unattended_v476_479.json` (2/4 PASS, wall 384.5 s, stopped_reason `completed`).
