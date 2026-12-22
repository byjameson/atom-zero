# RESULT: Cava Agent self-maintenance gate v341 - 0/1 FAIL

Status 2026-12-23: v341 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). Model edit was rejected by the shape
guard and repair produced no change; hidden tests failed. The real reference
fix is applied to the product. No capability claim follows.

- Base commit: `57cdb997` (package commit `bdc0656e`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed, 9 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/doc_ingest.py:_HTMLBlocks._flush:lines:104:108`.
  Contract: task `doc_ingest_html_inline_tag_spacing`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v341/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates11` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 55.6 s; wall 74.4 s; model calls 4, edit steps 2,
  `diff_lines: 18`, errors `['ValueError: region block must contain statements,
  not a full function/class', 'ValueError: edit produced no change']`.
- Trace: baseline 9 passed / 6 failed; model attempt rejected by shape guard,
  final hidden 1 passed / 14 failed; repair produced no change.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/doc_ingest.py`; hidden
  tests placed in NEW separate file
  `tests/test_doc_ingest_html_inline_tag_spacing.py`.
- Targeted tests: `tests/test_doc_ingest.py
  tests/test_doc_ingest_html_inline_tag_spacing.py` **35 passed** (20 prior +
  15 hidden).
- Real-issue tally after v341: **155/319** (v340 155/318, v341 0/1 fail).

Artifacts: `data/cava_selfmaint_v341/results/`.
