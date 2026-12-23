# Pre-registration: Cava Agent self-maintenance gate v415

Frozen 2026-12-23, before the v415 hidden test package is committed and before
any run. v1-v411 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-63 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a97832b9`.
- Selector: `--replace-region src/atomzero/tool_planner.py:_text:lines:43:43`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_tool_planner_text_del_control_char_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### tool_planner._text DEL control character

In `src/atomzero/tool_planner.py`, `_text()` rejects `ord(ch) < 32` except tab/newline but accepts DEL (0x7f), even though the error contract rejects control characters. DEL in plan text arguments and `planner_prompt` requests is accepted. DEL (0x7f) in any text argument or planner request must raise `ToolPlanError('... contains control characters')`; existing C0 rejection, allowed tab/newline, ordinary Unicode and valid plans stay unchanged.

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
