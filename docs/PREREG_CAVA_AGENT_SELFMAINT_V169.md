# Pre-registration: Cava Agent self-maintenance gate v169

Frozen 2026-12-19, before the v169 hidden test package is committed and
before any run. v1-v168 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/timeline.py:extract_timeline:find:for sentence in _sentences`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### A year-only mention is dropped when the sentence also has a full date

`extract_timeline` in `src/atomzero/timeline.py` records full-date matches
and then `continue`s, so the `YEAR_RE` pass never runs for that sentence: a
sentence such as "The launch was on 5 January 2020 and a follow-up happened
in 2021." loses the 2021 event. Scanning the years unconditionally would
report the year inside the full date again, so year matches covered by a
full-date span must be skipped.

Record the full-date events and still scan the sentence for year-only
mentions, skipping any year match inside a full-date span.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
