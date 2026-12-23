# Pre-registration: Cava Agent self-maintenance gate v433

Frozen 2026-12-24, before the v433 hidden test package is committed and before
any run. v1-v431 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-68 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `7993d5ee`.
- Selector: `--replace-region src/atomzero/instruction_repair.py:_int_value:lines:144:150`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_instruction_repair_int_value_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### instruction_repair._int_value overflow

In `src/atomzero/instruction_repair.py`, `_int_value()` calls `int(value)` inside `except (TypeError, ValueError)`; non-finite values such as `float('inf')`, JSON `1e400` or `Decimal('Infinity')` raise `OverflowError`, escaping `repair_candidates()` instead of treating the count as invalid (None). Overflowing `_int_value()` values must return `None` and leave `repair_candidates()` candidates unchanged; valid integer, numeric-string, float truncation, bool and nan handling stays unchanged.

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
