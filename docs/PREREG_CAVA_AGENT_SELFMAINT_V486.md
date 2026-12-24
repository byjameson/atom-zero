# Pre-registration: Cava Agent self-maintenance gate v486

Frozen 2026-12-24, before the v486 hidden test package is committed and before
any run. v1-v483 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-81 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a3062f86`.
- Selector: `--replace-region src/atomzero/chat_human.py:_task_label:lines:133:136`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_chat_human_task_label_malformed_tags_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_human._task_label malformed tags guard

In `src/atomzero/chat_human.py`, `_task_label()` catches only ValueError around `_normalize_tags`: non-iterable tags raise TypeError, dict tags leak keys and bytes/bytearray tags iterate integer byte values into the label. Malformed tags (non-iterable/bool/object/dict/bytes/bytearray) must yield plain labels with no tags suffix; valid list/comma string/None/empty tags, invalid-element fallback, due/priority formatting and other fields stay unchanged.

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
