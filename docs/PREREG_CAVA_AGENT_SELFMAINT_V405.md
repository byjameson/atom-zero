# Pre-registration: Cava Agent self-maintenance gate v405

Frozen 2026-12-23, before the v405 hidden test package is committed and before
any run. v1-v403 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-61 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `f0edd412`.
- Selector: `--replace-region src/atomzero/priority.py:_tags:lines:48:48`.
- Hidden tests (13 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_priority_tags_json_value_error_fallback_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### priority._tags oversized-int tag JSON ValueError

In `src/atomzero/priority.py`, `_tags()` parses a string `tags` field with `json.loads` inside `except json.JSONDecodeError`. A JSON integer literal over Python's 4300-digit limit makes `json.loads` raise a plain ValueError, escaping `_tags()`, `score_task()` and `rank_tasks()` instead of treating malformed tag JSON as empty. Malformed JSON tag text whose parse raises a plain ValueError (e.g. integer over the digit limit) must fall back to an empty tag set like JSONDecodeError; valid JSON tag strings and collection tags stay unchanged.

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
