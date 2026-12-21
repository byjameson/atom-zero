# Pre-registration: Cava Agent self-maintenance gate v271

Frozen 2026-12-22, before the v271 hidden test package is committed and before
any run. v1-v270 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `87f1f013`.
- Selector: `--replace-region src/atomzero/chat_server.py:resolve_adapter:lines:228:233`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_chat_server_resolve_adapter_metadata_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_server.resolve_adapter mishandles malformed active-adapter metadata

`resolve_adapter` misses UnicodeDecodeError, non-object JSON .get crashes and stringifies non-string paths.

`resolve_adapter("auto", active_file)` must return "" for missing/unreadable/non-UTF-8/invalid/non-object metadata or missing/null/non-string path, preserving explicit names and valid string paths.
## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
