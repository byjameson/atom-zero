# Pre-registration: Cava Agent self-maintenance gate v161

Frozen 2026-12-18, before the v161 hidden test package is committed and
before any run. v1-v160 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/expert_router.py:route_text:find:if code >= 3 and code >= max(doc, math) * 1.5:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### Classic arithmetic abstains when a document marker ties it

`route_text` in `src/atomzero/expert_router.py` requires each expert to beat
the others by 1.5x. `"What is the sum of 2 and 3?"` scores `doc=3` (from
`"what is the"`) and `math=3` (from `"sum of"`), so no branch fires and the
question is answered by `abstain` (`confidence 0.5`).

Replace the selected decision chain so a math score that is at least tied with
the document and code scores routes to the math expert before the 1.5x
document branch. Document questions without any math marker must keep routing
to the document expert.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
