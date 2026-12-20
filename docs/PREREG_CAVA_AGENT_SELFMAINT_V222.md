# Pre-registration: Cava Agent self-maintenance gate v222

Frozen 2026-12-20, before the v222 hidden test package is committed and
before any run. v1-v221 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `9201f797` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/jobs.py:_safe_relative_name` (complete
  top-level function, lines 50-62).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_jobs_reserved_device_path_validation_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### jobs._safe_relative_name accepts Windows reserved device names

`_safe_relative_name` accepts reserved Windows device names (case-insensitive,
with extensions, in any path component), letting `JobSpec`/`JobReceipt`
validation accept unsafe paths.

`_safe_relative_name` must reject Windows reserved device names (`CON`, `PRN`,
`AUX`, `NUL`, `COM1-9`, `LPT1-9`, case-insensitive, with extensions and in any
path component) while preserving ordinary safe names, existing traversal/alias
rejections, non-string rejection, and valid `JobSpec`/`JobReceipt` validation.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
