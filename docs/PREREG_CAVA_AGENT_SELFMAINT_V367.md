# Pre-registration: Cava Agent self-maintenance gate v367

Frozen 2026-12-23, before the v367 hidden test package is committed and before
any run. v1-v363 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-51 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a38a1326`.
- Selector: `--replace-region src/atomzero/teacher_notes.py:add_teacher_note:lines:62:64`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_teacher_notes_source_url_malformed_authority_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### teacher_notes.add_teacher_note malformed source_url authority

source_url with malformed ports (non-numeric, negative, >65535) or whitespace in authority is accepted and stored instead of ValueError.

Evaluate parsed.port inside try/except ValueError and reject whitespace in parsed.netloc, raising ValueError('source_url must be an http(s) URL'), preserving valid http(s) URLs and empty source_url.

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
