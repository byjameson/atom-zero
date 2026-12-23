# Pre-registration: Cava Agent self-maintenance gate v366

Frozen 2026-12-23, before the v366 hidden test package is committed and before
any run. v1-v363 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-51 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a38a1326`.
- Selector: `--replace-region src/atomzero/teacher_verification.py:_validated_result:lines:224:224`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_teacher_verification_reason_code_unhashable_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### teacher_verification._validated_result unhashable reason_code crashes

Malformed reason_code values that are unhashable JSON shapes (list/dict/tuple) leak TypeError from 'reason not in allowed' instead of the documented ValueError.

Check isinstance(reason, str) before membership test so unhashable reason codes raise the documented ValueError('result.reason_code is not valid for status') from verification_event, preserving valid reason codes.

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
