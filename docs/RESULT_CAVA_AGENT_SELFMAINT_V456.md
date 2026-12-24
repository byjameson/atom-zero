# RESULT: Cava Agent self-maintenance gate v456 - 1/1 PASS

Status 2026-12-24: v456 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates40`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit added `OverflowError` to both `(TypeError, ValueError)` guards in `DocMemory.source_evidence()` (it also duplicated the page clauses/params lines after the existing ones; functionally redundant same WHERE predicate), and all 11 hidden tests passed. Recorded honestly; task consumed, never reused. The clean reference fix is applied to the product.

- Base commit: `7d5147e4` (package commit `74441fd3`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/doc_memory.py:DocMemory.source_evidence:lines:1828:1839`.
  Contract: non-finite limit/page must raise the documented ValueError ('limit/page must be an integer') and never OverflowError; nan/bad strings/types, page bounds, valid evidence queries, integral float coercion, limit clamping and source validation stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v456/hidden/test_t1.py` (base 5 failed/6 passed; fixed 11 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates40` / `swift-orbit-7a` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 85.9 s; model calls 2, edit steps 1, errors `[]`,
  diff_lines 31.
- Model diff: `except (TypeError, ValueError, OverflowError)` for both limit
  and page conversions (plus redundant duplicated page-clause lines).
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/doc_memory.py`
  (`OverflowError` added to both except tuples, no duplication); hidden tests
  placed in new separate file
  `tests/test_doc_memory_source_evidence_nonfinite_limit_page_overflow.py`.
- Targeted tests: doc_memory/doc_ingest group (8 existing + 11 hidden)
  **168 passed**.
- Real-issue tally after v456: **207/431**.

Artifacts: `data/cava_selfmaint_v456/results/`; session summary `tmp/unattended_v456_459.json` (3/4 PASS, wall 452.4 s, stopped_reason `completed`).
