# RESULT: Cava Agent self-maintenance gate v40 - 1/1

Status 2026-12-15: the pre-registered v40 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V40.md`). The 14B
agent repaired `briefing.task_list_view` in one edit on the first model call:
the view's tasks are now independent copies. The hidden tests failed 1/3 on the
base and passed 3/3 with the reference fix; the briefing suite passed 31/31. No
capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `9a6002c1`; one detached worktree under `tmp/cava_gate_v40/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target, `find:` selector, strict region semantics,
  hardened parser, bounded extra repair round, checkpoints, 600 s budget,
  preserve/guard checks and the contract.
- Preserve pre-check: `sort_tasks` and `tasks` in the old source.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  Cloudflare quick tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 2 passed** on the base;
  **3 passed** after `reference_patch.py`; find-region smoke test passed
  **3/3**; `tests/test_briefing.py` **31 passed**.
- Wall time: **85.5 s**; model calls: 2 (plan + 1 edit); no repair needed.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V40-T1 task_list_view task aliasing | pass | 2 | 64.0 s | none |

The model's edit was:

```python
tasks = json.loads(json.dumps(sort_tasks(tasks, sort)))
```

It kept filtering, sorting and every view field; the human-reviewed product fix
uses the equivalent list-comprehension form with the same JSON round-trip.

## Human-reviewed product fix

- `src/atomzero/briefing.py`: the view's tasks are deep-copied after filtering
  and sorting.
- Regression test `test_task_list_view_copies_session_tasks` added to
  `tests/test_real_issue_regressions.py`.
- Targeted tests: **64 passed** (briefing + regressions).

## Decision

- Record 1/1 as the v40 result; real-issue tally is now **16/31**.
- Do not reuse this task after changing the agent/model.
- Next (v41, new prereg): other snapshot-returning APIs (`due_soon_view`,
  `overdue_view`, `task_search_view`) share the same helper pattern; pick one
  that still aliases, or move to `conversation_memory.export` if it leaks.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v40/results/summary.json`
- `data/cava_selfmaint_v40/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v40/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v40/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v40/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v40/run_gate.py`
