# RESULT: Cava Agent self-maintenance gate v37 - 1/1

Status 2026-12-15: the pre-registered v37 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V37.md`). This is
the first **three-region** pass: `ChatHuman.set_task_priority`,
`set_task_tags` and `reschedule_task` now return independent copies instead of
the internal task dict. The hidden tests failed 4/6 on the base and passed 6/6
with the reference fix; product chat-human tests passed 5/5. No capability,
benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `f8dbe731`; one detached worktree under `tmp/cava_gate_v37/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  three `--replace-region` targets, `find:` selectors, strict region semantics
  from v36, checkpoints, 600 s budget, preserve/guard checks and the contract.
- Preserve pre-check: `self.save` and `task` in all three old method sources.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  Cloudflare quick tunnel; preflight returned `OK`.
- Reference proof: hidden tests **4 failed, 2 passed** on the base;
  **6 passed** after `reference_patch.py`; three-region find-selector smoke
  test passed **6/6**; `tests/test_chat_human.py` **5 passed**.
- Wall time: **138.7 s**; model calls: 4 (plan + 3 edits); no repair calls;
  final trace written.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V37-T1 ChatHuman task-update returns (three regions) | pass | 4 | 126.5 s | none |

The model's three edits were exactly:

```python
return copy.deepcopy(task)   # set_task_priority
return copy.deepcopy(task)   # set_task_tags
return copy.deepcopy(task)   # reschedule_task
```

The suite stayed red after each of the first two edits (the other regions were
still unfixed, as expected) and turned green after the third. No over-narrowing,
no field loss, no validation change.

## Human-reviewed product fix

- `src/atomzero/chat_human.py`: the three `return task` statements now return
  `copy.deepcopy(task)`.
- The older standalone `research/chat_human.py` copy had the same bug in
  `set_task_tags`; it was mirrored to `copy.deepcopy(task)` for consistency.
- Regression tests: `test_chat_human_task_updates_copy_returned_dict`
  (`tests/test_real_issue_regressions.py`) and
  `test_task_tag_update_returns_independent_copy`
  (`tests/test_chat_human.py`). Targeted tests: **36 passed**.

## Decision

- Record 1/1 as the v37 result; real-issue tally is now **14/30**.
- Do not reuse this task after changing the agent/model.
- Next (v38, new prereg): `skills.SkillRegistry.list` (nested `triggers`
  shared) — a single-region list-typed issue in a different module, or the
  `_find` helpers if they prove to leak in practice.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v37/results/summary.json`
- `data/cava_selfmaint_v37/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v37/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v37/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v37/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v37/run_gate.py`
