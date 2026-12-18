# Pre-registration: Cava Agent self-maintenance gate v160

Frozen 2026-12-18, before the v160 hidden test package is committed and
before any run. v1-v159 tasks are not reused. This is a single-region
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

### A document pronoun beats an imperative code request

`route_text` in `src/atomzero/expert_router.py` scores markers by substring and
lets the document list win on pronouns. `"which"` is a strong document marker,
so an imperative code request such as
`"Fix the test which fails on Windows"` is routed to the document expert
(`doc=3`, `code=0`) even though it asks for a code fix.

Replace the selected decision chain so an imperative code marker
(`CODE_PRIMARY`) gives the code score a decisive boost before the experts are
compared. Routing for document questions that do not carry an imperative code
verb must stay unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
