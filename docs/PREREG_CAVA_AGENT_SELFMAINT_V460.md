# Pre-registration: Cava Agent self-maintenance gate v460

Frozen 2026-12-24, before the v460 hidden test package is committed and before
any run. v1-v459 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-75 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `7b89a93e`.
- Selector: `--replace-region src/atomzero/teacher_verification.py:_payload:lines:312:315`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_teacher_verification_payload_nonstring_keys_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### teacher_verification._payload non-string unknown keys

In `src/atomzero/teacher_verification.py`, `_payload()` reports unknown keys with `sorted(set(data) - INPUT_KEYS)` and `", ".join(unknown)`; non-string keys (int/None/float/bool/tuple) raise TypeError instead of the documented ValueError ('answer input has unknown key(s): ...'). Non-string unknown keys must raise the documented ValueError with stringified keys (never TypeError); valid payloads, missing answer/hits, non-mapping input and plain string-key error messages stay unchanged.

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
