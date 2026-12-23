# RESULT: Cava Agent self-maintenance gate v391 - 1/1 PASS

Status 2026-12-23: v391 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `726700d2` (package commit `08160be6`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/doc_memory.py:DocMemory.stats:lines:2028:2029`.
  Contract: `doc_memory_stats_distinct_source_count` — `integrity()["sources"]` counts `COUNT(DISTINCT source)` and a source is one logical document; `stats()["sources"]` must report the same distinct-source count.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v391/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates23` / `noble-raven-9a` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 63.3 s; wall 110.6 s; model calls 2, edit steps 1, errors `[]`, diff_lines 19.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/doc_memory.py`; hidden tests placed in
  NEW separate file `tests/test_doc_memory_stats_distinct_source_count.py`.
- Targeted tests: `tests/test_doc_memory*.py` **91 passed** (existing + 10 hidden).
- Real-issue tally after v391: **183/369**.

Artifacts: `data/cava_selfmaint_v391/results/`.
