# Pre-registration: Cava Agent self-maintenance gate v102

Frozen 2026-12-16, before the v102 hidden test package is committed and
before any run. v1-v101 tasks are not reused. This is a **single-region
undefined-name fix** gate on `src/atomzero/instruction_verifier.py` `main`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/instruction_verifier.py:main:find:report = {}`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### instruction_verifier.py `main` defines the repository root

`main` in `src/atomzero/instruction_verifier.py` builds data paths under the
global name `ROOT`, but the packaged module never defines `ROOT`. Running the
CLI with `--holdout` or `--train` raises `NameError` before any report is
produced, so both scoring paths are unusable.

Required behavior:

- Define the repository root inside `main` from
  `Path(__file__).resolve().parents[2]` (the module lives at
  `src/atomzero/instruction_verifier.py`) right before `report = {}`.
- Keep the rest of `main` and `parse_accuracy` behavior unchanged.
- Replace only the `report = {}` statement in `main` (adding the root
  definition immediately before it).

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
