# Pre-registration: Cava Agent self-maintenance gate v483

Frozen 2026-12-24, before the v483 hidden test package is committed and before
any run. v1-v479 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-80 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `2391250d`.
- Selector: `--replace-region src/atomzero/numeric_router.py:_turns:lines:137:138`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_numeric_router_turns_non_iterable_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### numeric_router._turns non-iterable messages

In `src/atomzero/numeric_router.py`, `_turns()` handles str/dict then checks `if not messages`; a truthy non-iterable (int, float, object) reaches the for loop and raises TypeError out of route_numeric/chat_server.numeric_answer instead of falling back. Non-iterable messages must yield no turns so route_numeric(5) etc returns {'handled': False} and numeric_answer(5) returns None; None/0/False/''/[], string/list/generator routing unchanged.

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
