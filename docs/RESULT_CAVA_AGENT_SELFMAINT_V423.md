# RESULT: Cava Agent self-maintenance gate v423 - 1/1 PASS

Status 2026-12-24: v423 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model excluded results carrying an `error` key from the passed count; hidden tests passed.

- Base commit: `b4d70ce5` (package commit `44f77b33`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/audit.py:summarize_results:lines:77:77`.
  Contract: any result carrying an `error` key must not count as passed and must count as failed; normal passed/failed/error counts, empty-input behavior and `ok` derivation stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v423/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates31` / `swift-matrix-03` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 56.0 s; wall 79.7 s; model calls 2, edit steps 1, errors `[]`, diff_lines 13.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/audit.py` (`summarize_results` excludes `"error" in result` from passed); hidden tests placed in
  new separate file `tests/test_audit_summarize_results_error_ok.py`.
- Targeted tests: `tests/test_audit*.py` **43 passed** (existing + 11 hidden).
- Real-issue tally after v423: **193/401**.

Artifacts: `data/cava_selfmaint_v423/results/`; session summary `tmp/unattended_v420_423.json` (stopped_reason `completed`, wall 488.3 s).
