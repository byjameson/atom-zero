# Pre-registration: Cava Agent self-maintenance gate v467

Frozen 2026-12-24, before the v467 hidden test package is committed and before
any run. v1-v463 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-76 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `ea18cf00`.
- Selector: `--replace-region src/atomzero/numeric_router.py:_money:lines:91:93`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_numeric_router_money_huge_amount_digit_limit_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### numeric_router._money >4300-digit amount

In `src/atomzero/numeric_router.py`, `_money()` formats integral Decimal amounts with `f"${int(value)}"`; a >4300-digit integer hits Python's int-to-string conversion limit and raises ValueError from route_numeric instead of answering deterministically. Huge integral Decimal amounts (including trailing .00) must format directly without the digit limit and route_numeric must return the exact budget answer; normal int/float/Decimal formatting, budget/time routes, 400-digit amounts and unhandled inputs stay unchanged.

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
