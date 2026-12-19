# Pre-registration: Cava Agent self-maintenance gate v181

Frozen 2026-12-19, before the v181 hidden test package is committed and
before any run. v1-v180 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/conversation_memory.py:_match_active`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### explicit cancel target type is overridden by lexical overlap

`ConversationMemory._match_active` in
`src/atomzero/conversation_memory.py` only checks an explicit
`rule|constraint|policy` or `task` word when the best token-overlap score is
below the 0.12 threshold. A constraint whose text overlaps words in the
cancel request can therefore beat the explicitly named target type: with an
open task "check the task list" and an active constraint "Do not cancel
tasks", `"cancel the task"` revokes the constraint and leaves the task open.

Honor an explicit target type before lexical scoring: if the text names a
rule/constraint/policy or task and that type is eligible, restrict the
candidates to that type (returning None if none exist), then score overlap
among the restricted candidates. Explicit `"Cancel that rule."` must still
revoke the constraint and pronoun/overlap cancels without an explicit type
must keep working.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
