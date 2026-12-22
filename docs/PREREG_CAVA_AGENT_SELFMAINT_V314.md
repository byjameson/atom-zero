# Pre-registration: Cava Agent self-maintenance gate v314

Frozen 2026-12-22, before the v314 hidden test package is committed and before
any run. v1-v312 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-35 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `01a19830`.
- Selector: `--replace-region src/atomzero/answerability.py:AnswerabilityGate.__init__:lines:378:386`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_answerability_gate_threshold_nonfinite_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### AnswerabilityGate non-finite thresholds clamp to 1.0/0.0

Explicit/env/profile thresholds of `nan`, `inf`, `-inf` (or strings) pass through finite conversion and clamp to `1.0`/`0.0` via `max(0.0, min(1.0, value))`; explicit `nan` with valid profile threshold 0.7 still becomes 1.0 instead of falling back to 0.7.

`AnswerabilityGate.__init__` must check `math.isfinite` on explicit/env threshold and profile fallback before clamping, raising inside existing fallback handling so non-finite values fall back to the profile threshold or 0.5 default.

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
