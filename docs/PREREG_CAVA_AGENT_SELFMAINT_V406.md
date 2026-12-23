# Pre-registration: Cava Agent self-maintenance gate v406

Frozen 2026-12-23, before the v406 hidden test package is committed and before
any run. v1-v403 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-61 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `f0edd412`.
- Selector: `--replace-region src/atomzero/scoreboard.py:_validate:lines:227:229`.
- Hidden tests (13 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_scoreboard_validate_nonstring_entry_keys_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### scoreboard._validate non-string entry keys

In `src/atomzero/scoreboard.py`, `_validate()` computes unknown keys with `sorted(set(entry) - RECORD_KEYS)` and joins them with `', '.join(unknown)`. Entries carrying non-string keys (int, None, float, tuple) or mixed str+non-str keys raise TypeError from sorted/join, leaking TypeError out of verify_runs, summarize_runs and write_jsonl instead of reporting validation errors. Non-string entry keys must be reported as unknown-key validation errors (stringified) instead of raising TypeError; verify_runs returns ok False errors and summarize_runs/write_jsonl raise contextual ValueError; valid entries and existing validation stay unchanged.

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
