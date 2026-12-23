# Pre-registration: Cava Agent self-maintenance gate v408

Frozen 2026-12-23, before the v408 hidden test package is committed and before
any run. v1-v407 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-62 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `f5163c74`.
- Selector: `--replace-region src/atomzero/doc_memory.py:extractive_summary:lines:468:471`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_extractive_summary_nonfinite_max_sentences_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doc_memory.extractive_summary non-finite max_sentences

In `src/atomzero/doc_memory.py`, `extractive_summary()` converts `max_sentences` with `int(max_sentences)` inside `except (TypeError, ValueError)`. A non-finite float (`inf`/`-inf`) raises OverflowError instead of falling back to the default 5 used for other invalid values. Non-finite `max_sentences` (inf/-inf) must fall back to the default 5 (clamped 1..20) like TypeError/ValueError; valid ints/coercions, dedup, truncation and empty-chunk behavior stay unchanged.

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
