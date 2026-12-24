# Pre-registration: Cava Agent self-maintenance gate v496

Frozen 2026-12-24, before the v496 hidden test package is committed and before
any run. v1-v495 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-84 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `eeda0ca6`.
- Selector: `--replace-region src/atomzero/doc_memory.py:DocMemory.add_blocks_result:lines:931:935`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_add_blocks_result_nonfinite_page_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doc_memory.DocMemory.add_blocks_result non-finite page

In `src/atomzero/doc_memory.py`, `add_blocks_result()` converts `page` with `int(page)` while only catching `(TypeError, ValueError)`; non-finite floats or Decimal Infinity raise OverflowError and abort the transaction instead of treating the page as missing. Non-finite `page` values (float inf/-inf/nan, Decimal Infinity/NaN, and string forms such as 'inf'/'nan') must be treated as `page=None` and stored; booleans and ordinary numeric strings keep existing int conversion; out-of-range integers like 10**30 must still raise sqlite3.OverflowError with the transaction rolled back; block/row behavior stays unchanged.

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
