# Pre-registration: Cava Agent self-maintenance gate v321

Frozen 2026-12-22, before the v321 hidden test package is committed and before
any run. v1-v318 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-37 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b2a4d34e`.
- Selector: `--replace-region src/atomzero/ml_safety.py:ModerationHead.score:lines:84:89`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_ml_safety_moderation_threshold_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### ModerationHead.score accepts invalid thresholds (NaN/out-of-range/bool/non-numeric)

`ModerationHead.score` passes the resolved threshold straight into `prob >= threshold`: NaN always refuses, threshold >1 silently never refuses, non-numeric leaks TypeError, booleans coerce; `HybridSafetyFilter` fails to fall back on invalid threshold.

`ModerationHead.score` must reject booleans, convert with `float()` inside a `(TypeError, ValueError, OverflowError)` guard raising `ValueError`, and require `math.isfinite(threshold)` with `0.0 <= threshold <= 1.0`, preserving valid thresholds and fallback behavior.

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
