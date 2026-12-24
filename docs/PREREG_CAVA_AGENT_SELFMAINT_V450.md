# Pre-registration: Cava Agent self-maintenance gate v450

Frozen 2026-12-24, before the v450 hidden test package is committed and before
any run. v1-v447 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-72 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `72466c59`.
- Selector: `--replace-region src/atomzero/scoreboard.py:_pytest_counts:lines:94:95`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_scoreboard_pytest_counts_oversized_digit_token_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### scoreboard._pytest_counts oversized digit token

In `src/atomzero/scoreboard.py`, `_pytest_counts()` converts matched tokens with `int(str(number).replace(',', ''))` without a guard; a >4300-digit token raises Python's raw int-conversion `ValueError` from the limit, escaping `parse_pytest_summary()` instead of returning None / documented ValueError or falling back to an earlier valid summary line. Oversized digit tokens (with or without commas) must return None from `_pytest_counts()` so malformed lines are skipped / parsed with the documented `no pytest totals found in output` error; valid summaries, thousands separators, last-line selection and non-string errors stay unchanged.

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
