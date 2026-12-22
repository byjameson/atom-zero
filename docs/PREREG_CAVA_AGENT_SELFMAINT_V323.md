# Pre-registration: Cava Agent self-maintenance gate v323

Frozen 2026-12-22, before the v323 hidden test package is committed and before
any run. v1-v321 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-38 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `6b024bb4`.
- Selector: `--replace-region src/atomzero/memory_ledger.py:MemoryLedger.append:lines:74:88`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_memory_ledger_non_mapping_content_bypass_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### MemoryLedger.append persists raw non-mapping content payloads

`MemoryLedger.append(..., before="private secret text")`, `after`, `meta`, list/tuple/int payloads are accepted and written to the JSONL ledger; `verify()` still returns ok=True, bypassing the content-free ledger contract.

`MemoryLedger.append` must validate `before`, `after` and `meta` are mappings (or None) after the content-key check and before creating/writing the ledger file, raising MemoryLedgerError, preserving valid behavior.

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
