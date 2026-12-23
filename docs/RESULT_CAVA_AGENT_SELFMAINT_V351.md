# RESULT: Cava Agent self-maintenance gate v351 - 1/1 PASS

Status 2026-12-23: v351 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit passed 5 failed / 4 passed; the repair edit added skip guards in `handle_starttag` (diff_lines 23) and all 9 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `e3520763` (package commit `e87a7c16`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4-10 failed, reference
  hidden passed).
- Selector: `--replace-region src/atomzero/doc_ingest.py:_HTMLBlocks.handle_starttag:lines:111:121`. Contract: `doc_ingest_html_starttag_skip_guard`.
- Hidden tests: 9 collected tests in
  `data/cava_selfmaint_v351/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates14` / `brave-eagle-87` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 87.1 s; wall 117.8 s; model calls 3, edit steps 1,
  errors `[]`.
- Trace: baseline 5 failed / 4 passed; first edit rejected by hidden tests (5 failed / 4 passed); repair edit added `return` on skip entry and `not self._skip` guards (diff_lines 23); repair tests 9 passed / 0 failed.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/doc_ingest.py`;
  hidden tests placed in NEW separate file `tests/test_doc_ingest_html_starttag_skip_guard.py`.
- Targeted tests: `tests/test_doc_ingest.py tests/test_doc_ingest_html_starttag_skip_guard.py` **29 passed** (20 prior + 9 hidden).
- Real-issue tally after v351: **161/329**.

Artifacts: `data/cava_selfmaint_v351/results/`.
