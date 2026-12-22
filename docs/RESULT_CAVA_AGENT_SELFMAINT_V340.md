# RESULT: Cava Agent self-maintenance gate v340 - 0/1 FAIL

Status 2026-12-23: v340 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). Both model/repair attempts returned
empty fenced blocks with no edit applied; hidden tests stayed at baseline. The
real reference fix is applied to the product. No capability claim follows.

- Base commit: `57cdb997` (package commit `bdc0656e`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed, 9 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/knowledge_graph.py:extract_entities:lines:71:80`.
  Contract: task `knowledge_graph_extract_entities_turkish_dedup`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v340/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates11` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 87.3 s; wall 106.8 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `['ValueError: empty region block',
  'ValueError: empty region block']`.
- Trace: baseline 9 passed / 6 failed; both model and repair returned empty
  fence markers; final hidden remained 9 passed / 6 failed.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/knowledge_graph.py`;
  hidden tests placed in NEW separate file
  `tests/test_knowledge_graph_extract_entities_turkish_dedup.py`.
- Targeted tests: `tests/test_knowledge_graph.py
  tests/test_knowledge_graph_clamp_bounds.py
  tests/test_knowledge_graph_extract_entities_turkish_dedup.py` **34 passed**
  (19 prior + 15 hidden).
- Real-issue tally after v340: **155/318** (v339 155/317, v340 0/1 fail).

Artifacts: `data/cava_selfmaint_v340/results/`.
