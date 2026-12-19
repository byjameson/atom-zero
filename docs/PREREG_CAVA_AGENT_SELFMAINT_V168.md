# Pre-registration: Cava Agent self-maintenance gate v168

Frozen 2026-12-19, before the v168 hidden test package is committed and
before any run. v1-v167 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/timeline.py:_sentences:find:return [part.strip() for part`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### An abbreviated month date is split and drops to year precision

`_sentences` in `src/atomzero/timeline.py` splits on every period followed by
whitespace, so "The launch was on Jan. 5, 2020." becomes "Jan." and
"5, 2020." before date extraction. `date_matches` recognises the full date
with day precision, but only the bare year is left after the split.

Do not split after a period when the next character is a digit (the day of
an abbreviated month); ordinary sentence boundaries must still split.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
