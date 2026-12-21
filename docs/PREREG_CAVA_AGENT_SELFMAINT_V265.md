# Pre-registration: Cava Agent self-maintenance gate v265

Frozen 2026-12-22, before the v265 hidden test package is committed and before
any run. v1-v264 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `9b66358d`.
- Selector: `--replace-region src/atomzero/teacher_verification.py:_validated_result:lines:227:233`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_teacher_event_status_count_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### teacher_verification._validated_result accepts inconsistent result shapes

Only verified conflicts/weak claims are validated; other statuses accept
contradictory counts.

`_validated_result` must reject internally inconsistent result shapes before
`verification_event` builds an event (empty/conflicted/insufficient_support/
no_sources/verified shape rules) while preserving valid verify_answer shapes.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
