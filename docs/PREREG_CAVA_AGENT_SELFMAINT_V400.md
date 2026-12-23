# Pre-registration: Cava Agent self-maintenance gate v400

Frozen 2026-12-23, before the v400 hidden test package is committed and before
any run. v1-v399 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-60 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `dbc1a90f`.
- Selector: `--replace-region src/atomzero/research_queue.py:_page_row:lines:57:66`.
- Hidden tests (15 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_research_queue_page_row_nonfinite_chunks_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### research_queue._page_row non-finite/bool/negative chunks

In `src/atomzero/research_queue.py`, `_page_row()` converts a fetcher page's `chunks` value with `int()` inside `except (TypeError, ValueError)`. A page carrying `float('inf')`, `-inf` or JSON `1e400` (loaded as `inf`) raises `OverflowError`, escaping `run_approved()` before the item is saved; booleans become 1 and negative counts are stored negative. `_page_row()` must normalize `chunks` to a non-negative integer: non-finite numbers (inf/-inf/NaN), booleans and non-numeric values count as 0, negative counts clamp to 0, valid counts keep their current conversion, and page source/title/preview handling is unchanged.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were
not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so gates use a
rented Lium RTX 4090 pod with the identical `kaggle/cava_14b_server.py`
Qwen2.5-14B-Instruct 4-bit nf4 server. Transport: local SSH port-forward
to the same pod server (`http://127.0.0.1:18001/generate` -> pod
`127.0.0.1:8000`); model/prompt/MAX_NEW/timeout/bands unchanged.
