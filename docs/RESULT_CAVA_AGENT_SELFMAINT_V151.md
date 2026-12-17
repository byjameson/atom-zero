# RESULT: Cava Agent self-maintenance gate v151 - 0/1

Status 2026-12-18: v151 failed **0/1** in the VPS-relayed bounded unattended
session on a Colab T4 endpoint. Model failure with a partially correct edit;
the task is consumed. No capability claim follows.

- Base commit: `667b9bf5`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/knowledge_graph.py:entity_sources:find:graph = build_graph(docs, limit_chunks=1000, max_entities=200)`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v151/hidden/test_t1.py` (2 tests: connections use the
  same window as the source scan, the graph sees the late chunk).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 101.1 s; model calls 3, edit steps 2, `diff_lines: 13`.
- Trace: baseline `1 failed, 1 passed`. The edit changed the chunk window to
  5000 (correct) but also replaced `max_entities=200` with an undefined
  `max_entities` name, so the hidden test still failed. The repair was
  rejected with `ValueError: edit produced no change`.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix (same chunk window, keep
  `max_entities=200`) is applied to `src/atomzero/knowledge_graph.py` with a
  regression test in `tests/test_knowledge_graph.py`.
- Real-issue tally after v151: **75/129** (v150 75/128, v151 0/1).

Artifacts: `data/cava_selfmaint_v151/results/`.
