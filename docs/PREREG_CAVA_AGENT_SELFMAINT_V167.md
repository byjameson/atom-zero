# Pre-registration: Cava Agent self-maintenance gate v167

Frozen 2026-12-19, before the v167 hidden test package is committed and
before any run. v1-v166 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/defect_scan.py:regex_group_overreads:find:if highest < 2:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### A group(1) read over a zero-group pattern is not reported

`regex_group_overreads` in `src/atomzero/defect_scan.py` skips a loop when
its highest group read is below 2 (`if highest < 2: continue`), so a loop
whose tuple contains a zero-group pattern while the body reads
`match.group(1)` is never flagged, although the zero-group entry raises
`IndexError: no such group` when it matches. Group 0 is the only index every
pattern has.

Lower the guard so a loop is skipped only when no positive group index is
read: a loop with a group(1) or higher read must inspect every tuple entry,
and a loop that reads only group(0) must stay clean.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
