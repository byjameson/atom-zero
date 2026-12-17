# Pre-registration: Cava Agent self-maintenance gate v152

Frozen 2026-12-18, before the v152 hidden test package is committed and
before any run. v1-v151 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/agent_bridge.py:main:find:if args.json:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### The agent bridge CLI crashes on a non-UTF-8 stdout

`main` in `src/atomzero/agent_bridge.py` prints the packet directly to
stdout, with `ensure_ascii=False` for JSON and the rendered markdown for the
human form. On a Windows console or redirected pipe whose encoding is the ANSI
code page (for example cp1254), any character the code page cannot represent
(Turkish letters outside the page, an emoji in a title) raises
`UnicodeEncodeError` and the CLI exits with a traceback instead of the packet.

Replace the selected `if args.json: ... else: ...` statement so the text is
printed normally when stdout can encode it and written as UTF-8 bytes when it
cannot. The JSON and markdown content must not change.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
