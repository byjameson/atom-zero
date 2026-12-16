# RESULT: Cava Agent self-maintenance gate v101 - 0/1

Status 2026-12-16: v101 failed **0/1** in the VPS-relayed bounded unattended
session (v99-v101; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `b20e50fc`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/doc_memory.py:add_citation_source:find:if source is None`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v101/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 241.0 s, gate 247.3 s; model calls 4 (plan + two edits + two
  repairs), edit steps 2, errors
  `ValueError: collateral change: preserved region token missing: field`
  and `ValueError: empty region block`, `diff_lines: 32`.
- Failure mode: the first edit replaced the guarded initialization with a
  larger default dictionary and dropped the `for field` provenance loop,
  failing the preserve check (`field` missing). The first applied repair
  kept the defaults and nested the field loop under `if source is None:`, so
  later hits never refreshed `verified`; the second repair emitted hundreds of
  empty fenced blocks and was rejected as an empty region block. Hidden tests
  remained failed (`verified` False instead of True).
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/doc_memory.py` (provenance field loop runs for every hit; the
  source row is created once; first title kept) with regression test
  `test_doc_memory_citation_refreshes_provenance` in
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Session outcome: v99 1/1, v100 0/1, v101 0/1; pass_rate 0.3333, wall
  508.6 s, `stopped_reason: too-many-failures`; cleanup exit 0.
- Real-issue tally after v101: **53/79** (v99 1/1 -> 53/77, v100 0/1 -> 53/78,
  v101 0/1 -> 53/79).

Artifacts: `data/cava_selfmaint_v101/results/`.
