# RESULT: Cava Agent self-maintenance gate v396 - 1/1 FAIL

Status 2026-12-23: v396 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `ValueError: empty region block`; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `69fd98de` (package commit `7295380a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/knowledge_graph.py:graph_path:lines:171:207`.
  Contract: `build_graph()` stores node ids with Turkish-aware `turkish_lower()`; `graph_path()` must fold node names, query strings and edge endpoints with the same identity so `"İstanbul"` matches `"istanbul"`.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v396/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates25` / `eager-eagle-78` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 101.5 s; wall 129.3 s; model calls 3, edit steps 2, errors `["ValueError: empty region block", "ValueError: empty region block"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/knowledge_graph.py` (import `turkish_lower`, fold node keys, source/target keys, edge endpoints and BFS start/goal); hidden tests placed in
  new separate file `tests/test_knowledge_graph_graph_path_turkish_dotted_i_identity.py`.
- Targeted tests: `tests/test_knowledge_graph*.py` **63 passed** (existing + 11 hidden).
- Real-issue tally after v396: **183/374**.

Artifacts: `data/cava_selfmaint_v396/results/`; session summary `tmp/unattended_v396_399.json` (stopped_reason `completed`, wall 430.7 s).
