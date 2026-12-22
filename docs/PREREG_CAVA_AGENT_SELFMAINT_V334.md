# Pre-registration: Cava Agent self-maintenance gate v334

Frozen 2026-12-22, before the v334 hidden test package is committed and before
any run. v1-v333 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-42 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `beacd24d`.
- Selector: `--replace-region src/atomzero/contradictions.py:_number_value:lines:169:182`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_contradictions_leading_zero_decimal_grouping_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### contradictions._number_value misparses leading-zero decimals as thousands grouping

`_number_value('0.125')` returns Decimal('125') and `_number_value('0,125')` likewise; `_canonical_measure('0.500','','kg')` returns `mass:500000` instead of `mass:500`; compare_sources reports false numeric_mismatch between 0.125 and 0.1250 percent.

`_number_value`/`_canonical_number`/`_canonical_measure` must not treat a leading-zero decimal with exactly three fractional digits as thousands-grouped integer; preserve valid thousands/dot-grouping/decimal comma/unit/scale/negative/long-number behavior.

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
