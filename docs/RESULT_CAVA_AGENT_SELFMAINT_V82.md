# RESULT: Cava Agent self-maintenance gate v82 - 0/1

Status 2026-12-16: v82 failed **0/1** in the VPS-relayed bounded unattended
session (v78-v83; `threshold 0`, `max-failures 2`). After v81 also failed, the
session stopped with `stopped_reason: too-many-failures` (2 consecutive
failures), so v83 was not executed and remains validated/unconsumed. Model
failure plus endpoint timeout; task consumed, not reusable. No capability claim
follows.

- Base commit: `56c448d0`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `ConversationMemory._hybrid_rerank:find:scored.sort(key=lambda
  item: (-item[0], str(item[1]["valid_from"])))` resolved to the tie-break
  sort in `src/atomzero/conversation_memory.py`.
- Hidden test: human-authored from the timestamp finder candidate
  (`conversation_memory.py:496 ConversationMemory._hybrid_rerank
  [lexical-timestamp-sort]`).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 304.8 s, gate 310.6 s; model calls 3 (plan + edit + failed
  repair), edit steps 2, errors `["RuntimeError: model request failed:
  timed out"]`, `diff_lines: 22`. Session wall: 1545.8 s; pass rate 0.4
  (v78 0/1, v79 1/1, v80 1/1, v81 0/1, v82 0/1; v83 not run).
- Failure mode: first edit applied (22-line diff) mapping missing
  `valid_from` via a default but calling `datetime.fromisoformat` without
  catching invalid values (`valid_from="not-a-date"` raised `ValueError`;
  hidden result 1 failed / 1 passed). The repair model request timed out after
  two 120 s attempts and no improved block was returned; the applied first
  edit stayed at 1/2 hidden tests.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/conversation_memory.py` (`_hybrid_rerank` scores by
  `(-score, utc_instant)` with Z/z normalization, naive-as-UTC, missing or
  invalid values mapped to `-inf` before valid ones) with regression test
  `test_hybrid_rerank_tie_breaks_by_valid_from_instant` in
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Agent/server hardening after the session:
  `kaggle/cava_14b_server.py` lowers `MAX_NEW_TOKENS` to 512, moves `_inputs`
  into the try/finally cleanup scope, and maps `RuntimeError` CUDA-OOM
  messages to HTTP 503. `research/cava_function_agent.py` sets
  `MODEL_ATTEMPTS=1`, includes an explicit no-`def`/no-helper instruction in
  the applied-but-failing repair hint, raises the hidden-test prompt cap to
  3000 chars, and trims graph/previous-body caps to stay within the 3072-token
  server cap. See `docs/CAVA_AGENT_MEMORY_AND_REPAIR_FIX_2026-12-16.md`.
- Real-issue tally after v82: **39/60** (v78 0/1 -> 37/56, v79 1/1 -> 38/57,
  v80 1/1 -> 39/58, v81 0/1 -> 39/59, v82 0/1 -> 39/60).

Artifacts: `data/cava_selfmaint_v82/results/`.
