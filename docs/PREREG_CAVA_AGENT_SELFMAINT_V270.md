# Pre-registration: Cava Agent self-maintenance gate v270

Frozen 2026-12-22, before the v270 hidden test package is committed and before
any run. v1-v267 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `dee28784`.
- Selector: `--replace-region src/atomzero/self_improve.py:_run_adapter_curriculum:lines:292:299`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_self_improve_curriculum_result_encoding_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### self_improve._run_adapter_curriculum leaks UnicodeDecodeError

Result JSON read catches OSError but not UnicodeError, leaking UnicodeDecodeError for UTF-16/invalid UTF-8 files.

`_run_adapter_curriculum` must report such files as structured result_unreadable error without leaking UnicodeDecodeError, preserving missing/invalid/non-object/failed/threshold/valid-pass behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
