# RESULT: Cava Agent self-maintenance gate v81 - 0/1

Status 2026-12-16: v81 failed **0/1** in the VPS-relayed bounded unattended
session (v78-v83; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `56c448d0`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `ConversationMemory._neural_rerank:find:scored.sort(key=lambda
  item: (-item[0], str(item[1]["valid_from"])))` resolved to the tie-break
  sort in `src/atomzero/conversation_memory.py`.
- Hidden test: human-authored from the timestamp finder candidate
  (`conversation_memory.py:477 ConversationMemory._neural_rerank
  [lexical-timestamp-sort]`).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 98.0 s, gate 103.4 s; model calls 3 (plan + edit + repair),
  edit steps 2, errors `["ValueError: region block must contain statements,
  not a full function/class"]`, `diff_lines: 19`.
- Failure mode: first edit applied (19-line diff) mapping missing
  `valid_from` to `datetime.min` but calling `datetime.fromisoformat` without
  catching invalid values (`valid_from="not-a-date"` raised `ValueError`;
  hidden result 1 failed / 1 passed). The repair round added a top-level
  `def parse_valid_from(valid_from)` helper before the sort statement; the
  region validator rejected the block as a function/class definition.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/conversation_memory.py` (`_neural_rerank` scores by
  `(-score, utc_instant)` with Z/z normalization, naive-as-UTC, missing or
  invalid values mapped to `-inf` before valid ones) with regression test
  `test_neural_rerank_tie_breaks_by_valid_from_instant` in
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Real-issue tally after v81: **39/59**.

Artifacts: `data/cava_selfmaint_v81/results/`.
