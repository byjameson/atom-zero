# RESULT: Cava Agent self-maintenance gate v113 - 0/1

Status 2026-12-16: v113 failed **0/1** in the VPS-relayed bounded unattended
session (v111-v113; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `70c145fc`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/knowledge_graph.py:entity_sources:find:"matched_chunks": len(sources),`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v113/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 183.9 s, gate 190.0 s; model calls 3 (plan + edit + repair),
  edit steps 2; edit tests failed, repair raised
  `ValueError: edit produced no change`, `diff_lines: 32`.
- Failure mode: the model inserted a second matching scan before the return
  dict and reported its count, but left the existing scan that already appends
  unconditionally to `sources`; when matches were below `limit`, `sources` was
  duplicated (4 entries instead of 2), failing the unchanged-behavior test.
  The repair emitted a similar loop and did not change the region.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/knowledge_graph.py` (count matching chunks across
  `docs.chunks(5000)` in a separate counter without appending to `sources`)
  and regression test
  `test_knowledge_graph_entity_sources_reports_total_matches` added to
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Session outcome: v111 0/1, v112 1/1, v113 0/1; pass_rate 0.3333, wall
  392.1 s, `stopped_reason: completed`; cleanup exit 0.
- Real-issue tally after v113: **59/91** (v111 0/1 -> 58/89, v112 1/1 -> 59/90,
  v113 0/1 -> 59/91).

Artifacts: `data/cava_selfmaint_v113/results/`.
