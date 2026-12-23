# Pre-registration: Cava Agent self-maintenance gate v404

Frozen 2026-12-23, before the v404 hidden test package is committed and before
any run. v1-v403 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-61 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `f0edd412`.
- Selector: `--replace-region src/atomzero/briefing.py:_tag_audit_event_line:lines:574:574`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_briefing_tag_audit_event_line_non_list_task_ids_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### briefing._tag_audit_event_line non-list task_ids

In `src/atomzero/briefing.py`, `_tag_audit_event_line()` builds the IDs suffix with `', '.join(f'#{value}' for value in event.get('task_ids', []))` without checking the type. An event with int/None/float `task_ids` raises TypeError, while dict/string task_ids iterate keys/characters into bogus `#...` ids. `_tag_audit_event_line()` must render a tag-audit event line without raising or inventing ids when `task_ids` is not a list/tuple: non-list/None/string/dict values are ignored (no `[#...]` suffix), while list/tuple task_ids and the rest of the line stay unchanged.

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
