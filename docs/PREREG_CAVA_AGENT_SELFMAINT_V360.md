# Pre-registration: Cava Agent self-maintenance gate v360

Frozen 2026-12-23, before the v360 hidden test package is committed and before
any run. v1-v359 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-50 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a7b987b9`.
- Selector: `--replace-region src/atomzero/self_improve.py:run_loop:lines:691:697`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_self_improve_invalid_ledger_rewrite_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### self_improve.run_loop persists invalid decision ledger

run_loop can complete after rewriting/corrupting an invalid pre-existing decision ledger instead of failing before any ledger or scoreboard write.

Validate the pre-existing ledger first and raise ValueError for invalid entries before any ledger/scoreboard write; preserve valid ledger behavior and immutable persistence rules.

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
