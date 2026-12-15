# Pre-registration: Cava Agent self-maintenance gate v82

Frozen 2026-12-16, before the v82 hidden test package is committed and before any
run. v1-v81 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/conversation_memory.py`
`ConversationMemory._hybrid_rerank`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the read-only timestamp audit flagged by the timestamp
finder branch (`research/timestamp_finder.py`, benchmark 5/5 recall on known
fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/conversation_memory.py:ConversationMemory._hybrid_rerank:find:scored.sort(key=lambda item: (-item[0], str(item[1]["valid_from"])))`.
- Hidden tests copied into `tests/test_cava_v82_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to one repair round.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### conversation_memory.py `_hybrid_rerank` tie-breaks equal scores by UTC `valid_from` instant

`ConversationMemory._hybrid_rerank` in
`src/atomzero/conversation_memory.py` sorts equal-score rows by the raw
`valid_from` string, so offset, trailing-Z and fractional ISO timestamps are
ordered by bytes instead of by UTC instant.

Required behavior:

- Replace only the `scored.sort(...)` statement in `_hybrid_rerank`.
- Sort equal-score rows ascending by the UTC instant parsed from `valid_from`:
  normalize trailing Z/z, accept offsets and fractional seconds, treat naive
  values as UTC, and map missing or invalid values before valid ones.
- Keep the existing score-descending order and stable order on equal instants.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
