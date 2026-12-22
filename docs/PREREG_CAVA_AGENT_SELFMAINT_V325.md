# Pre-registration: Cava Agent self-maintenance gate v325

Frozen 2026-12-22, before the v325 hidden test package is committed and before
any run. v1-v324 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-39 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `cd485e93`.
- Selector: `--replace-region src/atomzero/proactive.py:_parse_datetime:lines:103:107`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_proactive_parse_datetime_offset_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### proactive._parse_datetime leaks OverflowError on extreme timezone offsets

`_parse_datetime` catches only `ValueError` around `_as_local(datetime.fromisoformat(candidate))`, so timestamps like `0001-01-01T00:00:00+05:00` or `9999-12-31T23:59:59-05:00` leak `OverflowError: date value out of range` through `_last_at`, `_has_timing`, `_count_today` and `should_initiate`.

`_parse_datetime` must catch `(ValueError, OSError, OverflowError)` around `_as_local(datetime.fromisoformat(candidate))` so out-of-range offsets fall through to existing fallbacks/None, preserving normal timestamps/objects/numbers.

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
