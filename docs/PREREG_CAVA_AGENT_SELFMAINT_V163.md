# Pre-registration: Cava Agent self-maintenance gate v163

Frozen 2026-12-18, before the v163 hidden test package is committed and
before any run. v1-v162 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/rerank.py:score_candidate:find:refusal = bool(REFUSAL.search(`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### An idiom is scored as a refusal

`score_candidate` in `src/atomzero/rerank.py` marks a candidate as a refusal
whenever `REFUSAL` matches, and the pattern starts with a bare `i can't`. The
common idiom "I can't believe ..." therefore demotes a candidate that actually
contains the answer: for `"I can't believe the launch code is L-7781!"` the
`useful` and `clean` fields drop to zero and a content-free note is chosen
instead.

Replace the selected refusal computation so an "I can't believe/wait/stop/even"
idiom is not treated as a refusal while a real refusal
("I can't help with that.") still is. The marker check must stay.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
