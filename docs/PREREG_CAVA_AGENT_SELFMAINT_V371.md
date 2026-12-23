# Pre-registration: Cava Agent self-maintenance gate v371

Frozen 2026-12-23, before the v371 hidden test package is committed and before
any run. v1-v367 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-52 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `dde03c39`.
- Selector: `--replace-region src/atomzero/feedback.py:FeedbackStore._next_id:lines:78:79`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_feedback_next_id_malformed_stored_id_value_error_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### feedback.FeedbackStore._next_id malformed stored ID

isdigit() is true for huge digits or unicode digits but int() raises ValueError, so a malformed stored ID blocks FeedbackStore.add.

Wrap `nums.append(int(value[1:]))` in `try/except ValueError: continue`.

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
