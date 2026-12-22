# Pre-registration: Cava Agent self-maintenance gate v298

Frozen 2026-12-22, before the v298 hidden test package is committed and before
any run. v1-v297 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-30 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `ab56f5df`.
- Selector: `--replace-region src/atomzero/chat_server.py:Handler.do_GET:lines:4744:4749`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_chat_server_adapters_active_json_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_server GET /v1/learning/adapters crashes on malformed active_adapter.json

`Handler.do_GET` parses `active_adapter_file` with `json.loads(...).get("path", "")` inside an `except (OSError, json.JSONDecodeError)` block; valid non-object JSON (list/null/number/string/bool) raises `AttributeError` out of GET, non-string paths are stringified, and non-UTF-8 bytes leak `UnicodeDecodeError`.

`Handler.do_GET` must parse active adapter JSON into a variable, catch `(OSError, UnicodeDecodeError, json.JSONDecodeError)`, require a dict payload and a string `path`, otherwise set `active = ""`, preserving valid active paths and history entries.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
