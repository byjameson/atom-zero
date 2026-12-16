# Pre-registration: Cava Agent self-maintenance gate v106

Frozen 2026-12-16, before the v106 hidden test package is committed and
before any run. v1-v105 tasks are not reused. This is a **single-region
calendar-date validation** gate on `src/atomzero/contradictions.py`
`date_matches`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/contradictions.py:date_matches:find:1 <= day <= 31`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### contradictions.py `date_matches` validates real calendar dates

`date_matches` in `src/atomzero/contradictions.py` validates a full date with
`1 <= month <= 12 and 1 <= day <= 31`, accepting impossible dates such as
`2024-02-31`, `2023-02-29`, `February 31, 2024` and `31 April 2024` and
emitting fabricated ISO values that can create false `date_mismatch`
conflicts.

Required behavior:

- Replace the `if not (1 <= month <= 12 and 1 <= day <= 31 ...): continue`
  statement with real calendar validation: keep month and year bounds, then
  construct `datetime.date(year, month, day)` (a local `from datetime import
  date` inside the replacement block is fine) and `continue` when it raises
  `ValueError`.
- Valid leap days such as `2024-02-29` and ordinary dates must still be
  reported.
- Replace only that rejection statement in `date_matches`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
