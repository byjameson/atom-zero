# Pre-registration: Cava Agent self-maintenance gate v190

Frozen 2026-12-20, before the v190 hidden test package is committed and
before any run. v1-v189 tasks are not reused. This is a single-function gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict function semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `5b489398` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/agent_runner.py:_packet` (top-level
  function, lines 67-91).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_agent_runner_packet_allowed_files_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one function edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### agent_runner._packet accepts empty or tilde allowed_files entries

In `src/atomzero/agent_runner.py`, `_packet` validates `allowed_files` with
`path = Path(str(value))` and `not str(path).strip()`; for `""`,
`Path("")` is `Path(".")` so the blank check never fires and empty entries are
accepted. The loop also never applies the repository-relative `~` guard used
for check targets, so `"~/escape"` passes `_packet` and `prepare` moves past
packet validation before failing on repo checks or creating a worktree.

Reject empty/blank or `~`-prefixed `allowed_files` entries as `RunnerError`
before repository/worktree work (including through `prepare` and CLI), while
preserving valid relative paths with spaces and existing `Path` serialization
failure behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
