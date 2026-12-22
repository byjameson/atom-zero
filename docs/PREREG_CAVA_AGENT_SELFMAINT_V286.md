# Pre-registration: Cava Agent self-maintenance gate v286

Frozen 2026-12-22, before the v286 hidden test package is committed and before
any run. v1-v285 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-26 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `00dfc179`.
- Selector: `--replace-region src/atomzero/chat_human.py:_parse_due:lines:62:64`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_chat_human_parse_due_huge_days_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_human._parse_due leaks OverflowError/ValueError on huge day offsets

`_parse_due` catches only ValueError from `date.fromisoformat`; for an `"in N days"` / `"N days"` value with huge N (e.g. `9999999999` or a 5000-digit number), `int()`/`timedelta` arithmetic raises `OverflowError`/`ValueError`, leaking through `reschedule_task` and chat add/reschedule instead of returning `""` for an unparseable due date.

`_parse_due` must wrap the int conversion/timedelta arithmetic in `try/except (OverflowError, ValueError): return ""`, preserving today/tomorrow/ISO/valid in-N-days parsing, documented `ValueError("due date must be ...")` from `reschedule_task` on unparseable due dates, and graceful chat due-date parse error replies.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
