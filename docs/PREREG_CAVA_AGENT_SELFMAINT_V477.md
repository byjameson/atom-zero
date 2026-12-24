# Pre-registration: Cava Agent self-maintenance gate v477

Frozen 2026-12-24, before the v477 hidden test package is committed and before
any run. v1-v475 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-79 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `d6c853f5`.
- Selector: `--replace-region src/atomzero/answerability.py:_score_entropy:lines:112:118`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_answerability_score_entropy_large_finite_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### answerability._score_entropy large finite overflow

In `src/atomzero/answerability.py`, `_score_entropy()` sums raw scores; large finite scores such as `[1e308, 1e308]` overflow `sum()` to inf so probabilities underflow to 0 and entropy becomes 0.0 instead of the normalized uniform ~1.0. Large finite scores must normalize without overflow (scale invariant; equal huge scores -> entropy ~1.0); non-finite/malformed scores must not crash and stay finite in [0,1]; ordinary/negative/zero/single distributions stay unchanged.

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
