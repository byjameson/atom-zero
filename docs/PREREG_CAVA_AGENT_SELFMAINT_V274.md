# Pre-registration: Cava Agent self-maintenance gate v274

Frozen 2026-12-22, before the v274 hidden test package is committed and before
any run. v1-v273 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `52a245a6`.
- Selector: `--replace-region src/atomzero/chat_server.py:Handler._improvement_ledger:lines:6444:6447`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_chat_server_improvement_ledger_unicode_split_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_server.Handler._improvement_ledger splits JSONL on Unicode separators

`_improvement_ledger` uses `splitlines()`, breaking JSON strings containing U+2028/U+2029/U+0085.

`Handler._improvement_ledger` must split JSONL only on "\n" preserving Unicode-separator records and normal/CRLF/blank/missing/malformed behavior.
## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
