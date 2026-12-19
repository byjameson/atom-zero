# Pre-registration: Cava Agent self-maintenance gate v182

Frozen 2026-12-19, before the v182 hidden test package is committed and
before any run. v1-v181 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/agent_runner.py:run_packet`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### run_packet rejects an empty runner only after creating a worktree

`run_packet` in `src/atomzero/agent_runner.py` calls `prepare(...)` before
validating `runner_command`. An empty runner list/string therefore raises
`RunnerError("runner command is empty")` only after creating the worktree and
branch, leaving both behind and making a valid retry fail with
`worktree already exists`.

Validate and normalize `runner_command` before calling `prepare`; reject an
empty command without creating a worktree or branch. Valid runner commands,
timeout handling, packet verification and retries on the same paths must keep
working.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
