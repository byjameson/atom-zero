# RESULT: Cava Agent self-maintenance gate v388 - 1/1 FAIL

Status 2026-12-23: v388 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `SyntaxError: unmatched '}'` and the final diff was empty, leaving base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `726700d2` (package commit `08160be6`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/knowledge_graph.py:build_graph:lines:103:140`.
  Contract: `knowledge_graph_build_graph_turkish_dotted_i_identity` — `extract_entities` de-duplicates entities with `morphology.turkish_lower`, treating dotted capital `İ` and ASCII `I` spellings as the same entity. `build_graph` must aggregate nodes, edges, sorting, allowed-node filtering and node ids with the same Turkish-aware lowercase rule.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v388/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates23` / `noble-raven-9a` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 85.6 s; wall 121.4 s; model calls 3, edit steps 2, errors `["SyntaxError: unmatched '}' (<unknown>, line 137)", ...]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/knowledge_graph.py`; hidden tests placed in
  NEW separate file `tests/test_knowledge_graph_build_graph_turkish_dotted_i_identity.py`.
- Targeted tests: `tests/test_knowledge_graph*.py` **52 passed** (existing + 10 hidden).
- Real-issue tally after v388: **180/366**.

Artifacts: `data/cava_selfmaint_v388/results/`.
