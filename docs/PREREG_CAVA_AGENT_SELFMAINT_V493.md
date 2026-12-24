# Pre-registration: Cava Agent self-maintenance gate v493

Frozen 2026-12-24, before the v493 hidden test package is committed and before
any run. v1-v491 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-83 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `1fdb5deb`.
- Selector: `--replace-region src/atomzero/improvement.py:record_decision:lines:762:765`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_improvement_record_decision_invalid_existing_ledger_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### improvement.record_decision invalid existing ledger

In `src/atomzero/improvement.py`, `record_decision()` only checks that the ledger is a list and never validates existing entries with `verify_ledger()`; a ledger with forbidden content keys or malformed entries silently grows and becomes invalid. Existing ledger entries must be validated before appending: forbidden content keys, non-dict/malformed/unknown-key/invalid-decision/version or partial gate entries raise ValueError and leave the ledger unchanged; valid empty/non-empty ledgers still append a verify_ledger-ok record; non-list ledger and invalid action/decision/note/timestamp errors stay unchanged.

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
