# Pre-registration: Cava Agent self-maintenance gate v155

Frozen 2026-12-18, before the v155 hidden test package is committed and
before any run. v1-v154 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/sandbox.py:sanitized_env:find:env.update({`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### The sandbox environment still exposes real credentials

`sanitized_env` in `src/atomzero/sandbox.py` promises a scrubbed environment
rooted in a temporary home, and `backend_info` says credential and token-like
variables are removed. The name heuristic only catches a few of them:
`MYSQL_PWD`, `SSH_AUTH_SOCK` and `GIT_CONFIG_GLOBAL` pass through verbatim, and
`APPDATA`/`LOCALAPPDATA`/`XDG_CONFIG_HOME` still point at the real user profile,
so `gh`, `gcloud`, `npm`, git and ssh can find real credentials inside the
sandbox.

Replace the selected `env.update({...})` statement so the profile directories
are redirected to the temporary home and the known credential carriers are
blanked. `HOME`, `USERPROFILE`, the temp variables and the existing git
hardening must stay unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
