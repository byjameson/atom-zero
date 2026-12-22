# Pre-registration: Cava Agent self-maintenance gate v336

Frozen 2026-12-22, before the v336 hidden test package is committed and before
any run. v1-v333 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-42 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `beacd24d`.
- Selector: `--replace-region src/atomzero/scoreboard.py:record_run:lines:196:205`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_scoreboard_record_run_timestamp_normalization_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### scoreboard.record_run stores non-canonical timestamps that verify_runs rejects

`record_run` stores `_stamp(now)` verbatim; surrounding whitespace or lowercase `z` suffix makes `verify_runs` reject the record that `record_run` just appended.

`record_run` must normalize valid ISO strings (strip surrounding whitespace, lowercase z suffix -> uppercase Z) before storing, preserving datetime/date/offset/fractional/negative validation behavior.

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
