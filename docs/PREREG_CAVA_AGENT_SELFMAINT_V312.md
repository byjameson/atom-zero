# Pre-registration: Cava Agent self-maintenance gate v312

Frozen 2026-12-22, before the v312 hidden test package is committed and before
any run. v1-v309 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-34 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `55472fcd`.
- Selector: `--replace-region src/atomzero/chat_human.py:ChatHuman.format_skill:lines:493:500`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_chat_human_format_skill_count_boundary_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_human.format_skill unanchored count match and huge-digit ValueError

The count phrase regex matches 'count' inside words like discount/account/recount, so `format_skill('apply discount to five items')` returns 'One, two, three, four, five.'; `format_skill('count from one to ' + '9'*5000)` raises `ValueError: Exceeds the limit (4300 digits)` instead of returning None.

`format_skill` must require a word boundary before `count` and wrap numeric target conversion in `try/except (OverflowError, ValueError)` returning None on invalid/huge targets, preserving valid count phrasing and other format skills.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so this gate is run on a rented Lium RTX 4090 pod using the identical `kaggle/cava_14b_server.py` Qwen2.5-Coder-14B-Instruct 4-bit nf4 server. Transport (frozen before run): local SSH port-forward to the same Lium pod server (`http://127.0.0.1:18001/generate` -> pod `127.0.0.1:8000`); endpoint server, model, prompt, MAX_NEW, timeout and decision bands are unchanged.
