# Pre-registration: Cava Agent self-maintenance gate v356

Frozen 2026-12-23, before the v356 hidden test package is committed and before
any run. v1-v355 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-49 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b9dc6cb2`.
- Selector: `--replace-region src/atomzero/answerability.py:_normalize_profile:lines:329:345`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_answerability_prevalence_huge_int_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### answerability._normalize_profile huge-int prevalence Overflows

_normalize_profile accepts or crashes on non-numeric/out-of-range prevalence including oversized JSON ints, leaking OverflowError instead of ValueError/invalid_profile.

Validate prevalence values as finite numbers within range before arithmetic; reject non-numeric/out-of-range/oversized ints with ValueError so load_profile raises ValueError and AnswerabilityGate disables with invalid_profile, preserving valid profiles.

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
