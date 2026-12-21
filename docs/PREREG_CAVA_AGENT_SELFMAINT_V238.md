# Pre-registration: Cava Agent self-maintenance gate v238

Frozen 2026-12-21, before the v238 hidden test package is committed and
before any run. v1-v237 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b5acd6f7` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/quickstart.py:main:lines:164:195` (reset_demo call through
  seed_demo call).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_quickstart_reset_ordering_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### quickstart.main runs destructive reset_demo before validating startup

`main` deletes the demo DB via `reset_demo` before validating repo/HF/asset
options, so failed startup still destroys existing demo data.

`quickstart.main` must validate CLI model options and required assets before
executing destructive `--reset-demo`, so a failed startup leaves any existing
demo database intact, while a successful `--reset-demo` still deletes it
before seeding.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
