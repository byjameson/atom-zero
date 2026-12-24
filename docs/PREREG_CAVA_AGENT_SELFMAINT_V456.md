# Pre-registration: Cava Agent self-maintenance gate v456

Frozen 2026-12-24, before the v456 hidden test package is committed and before
any run. v1-v455 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-74 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `7d5147e4`.
- Selector: `--replace-region src/atomzero/doc_memory.py:DocMemory.source_evidence:lines:1828:1839`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_source_evidence_nonfinite_limit_page_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doc_memory.DocMemory.source_evidence non-finite limit/page

In `src/atomzero/doc_memory.py`, `DocMemory.source_evidence()` guards `int(limit)` and `int(page)` with `except (TypeError, ValueError)` only; non-finite floats (inf/-inf) raise OverflowError instead of the documented ValueError('limit/page must be an integer'), escaping source_evidence. Non-finite limit/page must raise the documented ValueError ('limit/page must be an integer') and never OverflowError; nan/bad strings/types, page bounds, valid evidence queries, integral float coercion, limit clamping and source validation stay unchanged.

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
