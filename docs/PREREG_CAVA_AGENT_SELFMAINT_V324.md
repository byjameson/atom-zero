# Pre-registration: Cava Agent self-maintenance gate v324

Frozen 2026-12-22, before the v324 hidden test package is committed and before
any run. v1-v321 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-38 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `6b024bb4`.
- Selector: `--replace-region src/atomzero/evaluation.py:_command:lines:47:58`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_evaluation_check_target_escape_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### evaluation._command allows pytest/aisc targets outside project_root

`evaluation._command({"kind": "pytest", "target": "../escape.py"}, ...)` and absolute paths outside `project_root` return a pytest/aisc command that runs outside the project tree instead of raising ValueError.

`evaluation._command` must resolve pytest and aisc target paths and reject any path not `is_relative_to(root)` with ValueError before returning the command, preserving in-root relative/absolute/manual/CLI behavior.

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
