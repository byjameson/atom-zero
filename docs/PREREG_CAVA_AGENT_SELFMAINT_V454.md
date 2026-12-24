# Pre-registration: Cava Agent self-maintenance gate v454

Frozen 2026-12-24, before the v454 hidden test package is committed and before
any run. v1-v451 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-73 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e35e92f3`.
- Selector: `--replace-region src/atomzero/self_improve.py:_curriculum_command:lines:194:197`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_self_improve_curriculum_command_unmatched_quote_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### self_improve._curriculum_command unmatched quote

In `src/atomzero/self_improve.py`, `_curriculum_command()` calls `shlex.split(template, posix=False)` outside the RunnerError wrapper that protects placeholder formatting; a shell string with an unmatched quote raises raw `ValueError`, aborting `_run_adapter_curriculum()` / `run_loop()` instead of returning the documented error block with `reasons=['command_invalid']`. Unmatched-quote shell templates must raise `RunnerError` and produce `status='error'`, `reasons=['command_invalid']`, `returncode=None` blocks; valid shlex/list templates, placeholder format errors, empty templates and normal block behavior stay unchanged.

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
