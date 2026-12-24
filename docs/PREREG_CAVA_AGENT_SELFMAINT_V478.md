# Pre-registration: Cava Agent self-maintenance gate v478

Frozen 2026-12-24, before the v478 hidden test package is committed and before
any run. v1-v475 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-79 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `d6c853f5`.
- Selector: `--replace-region src/atomzero/ml_safety.py:ModerationHead._embed:lines:70:73`.
- Hidden tests (13 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_ml_safety_moderation_embed_nonfinite_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### ml_safety ModerationHead._embed non-finite validation

In `src/atomzero/ml_safety.py`, `ModerationHead._embed()` converts encoder values with float() but accepts NaN/inf vectors and leaks TypeError/IndexError for malformed/missing vectors. NaN embeddings flow into score() and produce a fake refuse verdict (`ml:1.000`) instead of ModerationModelError/rule fallback. Non-finite, empty, non-numeric or missing embedding vectors must raise ModerationModelError; HybridSafetyFilter/check and build_safety_filter must fall back to the exact rule filter; finite vectors (incl. tolist), score and rule priority stay unchanged.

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
