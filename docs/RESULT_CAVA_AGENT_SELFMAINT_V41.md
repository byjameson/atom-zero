# RESULT: Cava Agent self-maintenance gate v41 - 0/1

Status 2026-12-15: the pre-registered v41 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V41.md`). The hidden tests
failed 3/4 on the base and passed 4/4 with the reference fix; the briefing
suite passed 31/31. The model repaired the two `_open_tasks` regions but
corrupted the search region by pasting the selector text into the code; the
repair round then could not recover. No capability, benchmark or ASI/RSI claim
follows.

## Protocol

- Base commit: `3010d36d`; one detached worktree under `tmp/cava_gate_v41/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  three `--replace-region` targets, `find:` selectors, strict region
  semantics, bounded extra repair round, checkpoints, 600 s budget and the
  contract.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  **Pinggy** tunnel (Cloudflare quick tunnels returned HTTP 429 that day);
  preflight returned `OK`.
- Reference proof: hidden tests **3 failed, 1 passed** on the base;
  **4 passed** after `reference_patch.py`; three-region find-selector smoke
  test passed **4/4**; `tests/test_briefing.py` **31 passed**.
- Wall time: **237.2 s**; model calls: 7 (plan + 3 edits + 3 repairs); 6 edit
  steps; final trace written.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V41-T1 briefing views task aliasing (three regions) | fail | 7 | 227.6 s | selector text pasted into the search replacement |

## Failure mode detail

- Regions 1 and 2 (`overdue_view`, `due_soon_view`) were repaired correctly
  with `tasks = json.loads(json.dumps(_open_tasks(session_data)))`.
- Region 3 (`task_search_view`) received a block that included the literal
  selector lines:

  ```python
  find:tasks = json.loads(json.dumps(_open_tasks(session_data)))
  find:matches = json.loads(json.dumps(sort_tasks(search_tasks(
          session_data, query, status=status, due=due,
          priority=priority, tag=tag, today=today), sort)))
  ```

  `find:tasks = ...` is valid Python (a variable annotation on `find`), so the
  syntax/shape guards accepted it; `matches` was never assigned and the view
  broke.
- Repair round: `overdue_view`/`due_soon_view` repairs produced no change
  (rejected), and the search selector
  `find:matches = sort_tasks(search_tasks(` no longer existed because the
  statement had been replaced, so the edit was rejected too. Nothing applied
  in that round, so the bounded extra round did not run.

Harness observations for a future harness gate:

1. A region block containing `find:`-prefixed lines should be rejected (or the
   selector echo stripped) before applying.
2. Region selectors can become stale after an earlier edit in the same task;
   a fallback keyed on the assignment target (`matches`) would fail when the
   replacement changed the target name (`find:matches`). A stricter
   "unknown-name in block" check would catch it.

## Human-reviewed product fix

`src/atomzero/briefing.py`: `overdue_view`, `due_soon_view` and
`task_search_view` deep-copy their task lists (JSON round-trip) before
returning. Regression test `test_briefing_views_copy_session_tasks` added to
`tests/test_real_issue_regressions.py`. Targeted tests: **65 passed**
(briefing + regressions).

## Decision

- Record 0/1 as the v41 result; real-issue tally is now **16/32**.
- Do not reuse this task after changing the agent/model.
- Next (v42, new prereg): harness gate that rejects selector echoes /
  `find:`-prefixed lines in region blocks and re-anchors stale selectors by
  assignment target, tested with fake models.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v41/results/summary.json`
- `data/cava_selfmaint_v41/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v41/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v41/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v41/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v41/run_gate.py`
