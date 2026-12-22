# Pre-registration: Cava Agent self-maintenance gate v345

Frozen 2026-12-23, before the v345 hidden test package is committed and before
any run. v1-v342 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-45 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `1ee2e576`.
- Selector: `--replace-region src/atomzero/chat_human.py:_parse_list_task_filters:lines:178:186`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_chat_human_list_task_priority_word_order_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_human._parse_list_task_filters misparses 'high priority' word order

_parse_list_task_filters misparses the priority filter word order high priority; trailing word priority is treated as bare sort shorthand, so list tasks high priority yields wrong sort/priority and ChatHuman reply header includes ', priority first'.

_parse_list_task_filters must accept priority filter in either order (priority high and high priority) without treating trailing priority as bare sort shorthand, preserving bare priority sort shorthand, explicit sort priority/sorted by priority, combined filters and existing behavior.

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
