# Pre-registration: Cava Agent self-maintenance gate v480

Frozen 2026-12-24, before the v480 hidden test package is committed and before
any run. v1-v479 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-80 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `2391250d`.
- Selector: `--replace-region src/atomzero/briefing.py:render_plan:lines:1510:1514`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_briefing_render_plan_context_types_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### briefing.render_plan malformed context types

In `src/atomzero/briefing.py`, `render_plan()` assumes any truthy `plan['context']` is an iterable of dicts: non-iterable context raises TypeError, dict context iterates keys and non-dict items raise AttributeError on `.get()`. Only list/tuple context items that are dicts may render evidence; non-iterable/dict/string contexts and non-dict items must be ignored without raising; valid single/multiple item formatting, tuple context, defaults and text coercion stay unchanged.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were
not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so gates use a
rented Lium RTX 4090 pod with the identical `kaggle/cava_14b_server.py`
Qwen2.5-Coder-14B-Instruct 4-bit nf4 server. Transport: local SSH port-forward
to the same pod server (`http://127.0.0.1:18001/generate` -> pod
`127.0.0.1:8000`); model/prompt/MAX_NEW/timeout/bands unchanged.
