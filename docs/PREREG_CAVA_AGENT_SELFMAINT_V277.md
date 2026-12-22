# Pre-registration: Cava Agent self-maintenance gate v277

Frozen 2026-12-22, before the v277 hidden test package is committed and before
any run. v1-v276 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `4c6ab6ac`.
- Selector: `--replace-region src/atomzero/chat_server.py:Handler.do_POST:lines:4967:4968`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_chat_server_do_post_query_route_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_server.Handler.do_POST dispatches search on raw self.path

do_POST compares self.path including query string instead of parsed route, making search with query string fail.

`Handler.do_POST` must dispatch POST `/v1/documents/search` via parsed `route`, preserving query-less search, auth, invalid-JSON and unknown-route behavior.
## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
