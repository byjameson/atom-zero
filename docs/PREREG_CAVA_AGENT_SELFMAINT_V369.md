# Pre-registration: Cava Agent self-maintenance gate v369

Frozen 2026-12-23, before the v369 hidden test package is committed and before
any run. v1-v367 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-52 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `dde03c39`.
- Selector: `--replace-region src/atomzero/sandbox.py:run_command:lines:161:164`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_sandbox_run_command_infinite_timeout_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### sandbox.run_command infinite timeout OverflowError

int(float(inf)) raises OverflowError outside the except (TypeError, ValueError) guard instead of the documented ValueError('timeout must be an integer').

Add `OverflowError` to the timeout conversion `except` tuple.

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
