# Pre-registration: Cava Agent self-maintenance gate v424

Frozen 2026-12-24, before the v424 hidden test package is committed and before
any run. v1-v423 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-66 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `471eec0e`.
- Selector: `--replace-region src/atomzero/neural_embedder.py:NeuralReranker.rerank:lines:110:110`.
- Hidden tests (13 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_neural_reranker_rerank_negative_k_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### neural_reranker.rerank negative k

In `src/atomzero/neural_embedder.py`, `NeuralReranker.rerank()` uses `ranked[:k]` directly. A negative `k` slices from the end and returns suffix-dropped hits instead of an empty list for a non-positive limit. Non-positive `k` must return `[]`; positive/default ordering, precomputed `neural_score` handling, tie order, empty hits and input immutability stay unchanged.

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
