# Pre-registration: Cava Agent self-maintenance gate v98

Frozen 2026-12-16, before the v98 hidden test package is committed and before
any run. v1-v97 tasks are not reused. This is a **single-region default-value**
gate on `src/atomzero/self_code_diff.py` `_simple`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/self_code_diff.py:_simple:find:return {field: finding.get(field) for field in _FIELDS}`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### self_code_diff.py `_simple` defaults missing line to 0

`_validate_report` in `src/atomzero/self_code_diff.py` accepts a finding whose
`line` key is absent by defaulting it to `0`, and pairing also sorts absent
lines as `0`. However `_simple` builds the normalized dict with
`finding.get(field)`, so an absent `line` becomes `None`. Later `_sort`
evaluates `int(item.get("line", 0))`; because the key exists with value `None`,
`int(None)` raises `TypeError` and `compare_reports` crashes for valid reports
with a finding that omits `line`.

Required behavior:

- In `_simple`, replace only the return statement so the `line` field defaults
  to `0` when missing while every other field and explicit numeric line values
  are copied unchanged.
- Preserve validation errors for invalid line values, pairing, sorting,
  summary counts and report shape.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
