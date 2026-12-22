# Pre-registration: Cava Agent self-maintenance gate v307

Frozen 2026-12-22, before the v307 hidden test package is committed and before
any run. v1-v306 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-33 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `675035eb`.
- Selector: `--replace-region src/atomzero/escalation.py:_format_timestamp:lines:324:327`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_escalation_format_timestamp_utc_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### escalation._format_timestamp leaks OverflowError on extreme UTC conversions

`_format_timestamp` calls `stamp.astimezone(timezone.utc)` without catching `OverflowError`/`OSError`; inputs like `0001-01-01T00:00:00+14:00`, `9999-12-31T23:59:59-14:00` and aware datetimes with +14:00 offset raise `OverflowError: date value out of range` instead of `ValueError`, including through `record_escalation`.

`_format_timestamp` must wrap `stamp.astimezone(timezone.utc)` in `try/except (OSError, OverflowError)` and raise `ValueError("now is outside the supported UTC date range")`, preserving canonical UTC output for valid aware/naive/ISO inputs and existing ValueError behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so this gate is run on a rented Lium RTX 4090 pod using the identical `kaggle/cava_14b_server.py` Qwen2.5-Coder-14B-Instruct 4-bit nf4 server. Transport (frozen before run): local SSH port-forward to the same Lium pod server (`http://127.0.0.1:18001/generate` -> pod `127.0.0.1:8000`); endpoint server, model, prompt, MAX_NEW, timeout and decision bands are unchanged.
