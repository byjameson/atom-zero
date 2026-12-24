# Pre-registration: Cava Agent self-maintenance gate v440

Frozen 2026-12-24, before the v440 hidden test package is committed and before
any run. v1-v439 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-70 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `617d09df`.
- Selector: `--replace-region src/atomzero/answerability.py:AnswerabilityGate.probability:lines:400:404`.
- Hidden tests (13 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_answerability_probability_nonfinite_feature_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### answerability.AnswerabilityGate.probability non-finite feature

In `src/atomzero/answerability.py`, `AnswerabilityGate.probability()` mixes non-finite extracted features (NaN/inf `top_embedding` from a hit's `embedding_score`) into the linear score; `_sigmoid` then produces NaN/inf and clamping collapses them to 1.0/0.0, so enforce mode can fail open with probability 1.0 instead of treating a non-finite feature as 0.0. `probability()` must treat non-finite features as 0.0 so NaN/+/-inf embeddings match the zero-embedding baseline and enforce mode still refuses below threshold; finite features, missing scores, mode off, calibration and thresholds stay unchanged.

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
