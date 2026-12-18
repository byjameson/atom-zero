# Pre-registration: Cava Agent self-maintenance gate v162

Frozen 2026-12-18, before the v162 hidden test package is committed and
before any run. v1-v161 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/routed.py:RoutedModel.forward:find:except Exception:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### A tokenizer failure silently routes to the echo model

`RoutedModel.forward` in `src/atomzero/routed.py` wraps the tokenizer decode in
`try/except Exception` and sets `text = ""` on any error. An empty prompt routes
to the echo (benign chat) model, so a decode or id-shape failure silently
disables safety routing and sends the request to the least guarded path; the
exception is invisible to the caller.

Replace the selected decode block so a failure falls back to the base model -
the path that keeps the safety layer - instead of the echo model. The inner
`TypeError` fallback for tokenizers without `skip_special_tokens` must stay,
and normal prompts must route exactly as before.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
