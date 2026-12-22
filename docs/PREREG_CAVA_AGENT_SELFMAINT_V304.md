# Pre-registration: Cava Agent self-maintenance gate v304

Frozen 2026-12-22, before the v304 hidden test package is committed and before
any run. v1-v303 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-32 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e2ccb7e8`.
- Selector: `--replace-region src/atomzero/format_router.py:_arith:lines:71:75`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_format_router_arith_operand_boundaries_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### format_router._arith partially matches longer integers and decimal fractions

`_EXPR` has no operand boundaries, so `_arith` matches a suffix of a longer integer or fractional tail of a decimal: `12345678901 plus 1` returns `345678902`, `10000000000 times 2` returns `0`, `1.5 plus 2` returns `7`, `2 plus 3.5` returns `5` instead of leaving the reply unchanged.

`_arith` must reject a candidate whose matched span is adjacent to a digit or decimal point on the left/right (while allowing a sentence-ending period after the right operand), keeping the existing longer-expression guard and all valid arithmetic behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so this gate is run on a rented Lium RTX 4090 pod using the identical `kaggle/cava_14b_server.py` Qwen2.5-Coder-14B-Instruct 4-bit nf4 server and a Cloudflare quick tunnel. Model, prompt, MAX_NEW, timeout and decision bands are unchanged.
- Transport note (frozen before run): the Cloudflare quick tunnel hostname did not resolve, so gates use a local SSH port-forward to the same Lium pod server (`http://127.0.0.1:18001/generate` -> pod `127.0.0.1:8000`); endpoint server, model and config unchanged.
