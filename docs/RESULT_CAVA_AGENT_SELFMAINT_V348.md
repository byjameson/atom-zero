# RESULT: Cava Agent self-maintenance gate v348 - 1/1 PASS

Status 2026-12-23: v348 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 8 hidden tests passed on the first attempt with no repair round.
The real reference fix is applied to the product. No capability claim follows.

- Base commit: `2c888caf` (package commit `d1a3e837`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed, 3 passed;
  reference hidden 8 passed).
- Selector: `--replace-region src/atomzero/knowledge_graph.py:_entity_in_chunk:lines:256:260`.
  Contract: task `knowledge_graph_entity_in_chunk_case`.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v348/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates13` / `cosmic-wolf-f8` (RTX 4090, noble-fox-76),
  SSH-forwarded `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 61.3 s; wall 100.0 s; model calls 2, edit steps 1,
  `diff_lines: 18`, errors `[]`.
- Trace: model edit lowercased both needle and chunk before whole-word matching
  (diff_lines 18); all 8 hidden tests passed on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/knowledge_graph.py`;
  hidden tests placed in NEW separate file
  `tests/test_knowledge_graph_entity_in_chunk_case.py`.
- Targeted tests: `tests/test_knowledge_graph.py
  tests/test_knowledge_graph_clamp_bounds.py
  tests/test_knowledge_graph_extract_entities_turkish_dedup.py
  tests/test_knowledge_graph_entity_in_chunk_case.py` **42 passed**
  (34 prior + 8 hidden).
- Real-issue tally after v348: **159/326** (v347 158/325, v348 1/1 pass).

Artifacts: `data/cava_selfmaint_v348/results/`.
