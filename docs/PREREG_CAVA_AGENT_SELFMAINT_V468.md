# Pre-registration: Cava Agent self-maintenance gate v468

Frozen 2026-12-24, before the v468 hidden test package is committed and before
any run. v1-v467 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-77 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e15a4119`.
- Selector: `--replace-region src/atomzero/doc_memory.py:DocMemory.import_jsonl:lines:1231:1231`.
- Hidden tests (9 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_import_jsonl_falsy_source_coercion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doc_memory.DocMemory.import_jsonl falsy source coercion

In `src/atomzero/doc_memory.py`, `DocMemory.import_jsonl()` uses `record.get("source", "")`; explicit None/False/0 sources are stringified into 'None'/'False'/'0' and imported as bogus provenance instead of failing the line with 'source is required'. Falsy source metadata must be rejected as a failed line with 'source is required'; valid/truthy sources, trimming, case, export/import roundtrip, malformed records and blank-line handling stay unchanged.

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
