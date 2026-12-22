# Pre-registration: Cava Agent self-maintenance gate v287

Frozen 2026-12-22, before the v287 hidden test package is committed and before
any run. v1-v285 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-26 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `00dfc179`.
- Selector: `--replace-region src/atomzero/chat_human.py:ChatHuman.add_task:lines:343:344`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_chat_human_add_task_duplicate_id_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_human.ChatHuman.add_task reuses duplicate task IDs with missing/stale next_task

`add_task` trusts the persisted `next_task` counter verbatim; after `import_memory` with tasks but omitted next_task or a stale/hand-edited memory file, it returns an ID already present in tasks (e.g. [1, 1]) or below max existing ID+1 and then increments `next_task`, corrupting task identity.

`ChatHuman.add_task` must parse `next_task` defensively (`try/except (TypeError, ValueError, OverflowError)` defaulting to 1), scan existing task rows with dict/id exception guards and raise `tid` to at least `max(existing integer task id)+1` before setting `next_task = tid + 1`, preserving high valid `next_task`, malformed-row skipping, and sequential IDs.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
