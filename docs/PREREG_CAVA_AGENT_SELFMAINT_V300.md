# Pre-registration: Cava Agent self-maintenance gate v300

Frozen 2026-12-22, before the v300 hidden test package is committed and before
any run. v1-v297 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-30 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `ab56f5df`.
- Selector: `--replace-region src/atomzero/agent_bridge.py:_repository_relative:lines:44:48`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_agent_bridge_windows_path_segment_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### agent_bridge._repository_relative accepts Windows ADS and trailing dot/space path aliases

`_repository_relative` only rejects empty/./.. and leading `~` segments; Windows alternate-data-stream colon syntax (`a.py:stream`, `a.py::$DATA`) and components with trailing dots/spaces (`.. /escape.py`, `src/foo /a.py`, `src/a.py.`) are accepted in `allowed_files` and check targets.

`_repository_relative` must reject any path component that differs from `part.rstrip(" .")` or contains `":"`, raising `ValueError(f"{label} must name a repository-relative path: {value}")`, while preserving valid paths and existing absolute/drive/UNC/dotdot/tilde rejection.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
