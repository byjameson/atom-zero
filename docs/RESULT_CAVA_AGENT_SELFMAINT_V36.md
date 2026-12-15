# RESULT: Cava Agent harness gate v36 - 1/1

Status 2026-12-15: the pre-registered v36 **harness self-maintenance** gate
observed **1/1**, the "harness fix passes" band
(`docs/PREREG_CAVA_AGENT_SELFMAINT_V36.md`). The 14B agent repaired its own
`apply_edit` region path: a full class/method block is now rejected explicitly
instead of falling back to a whole-method replacement. This gate is tracked
separately from the real-issue tally (which stays 13/30). No capability,
benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `ddc8ea7e`; one detached worktree under `tmp/cava_gate_v36/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target
  (`research/cava_function_agent.py:apply_edit:find:except ValueError as exc:`),
  hardened last-two-fences parser, checkpoints, 600 s budget, preserve/guard
  checks and the contract.
- Preserve pre-check: `replace_region`, `old_text`, `selector`, `block` in the
  old `apply_edit` source.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  Cloudflare quick tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 1 passed** on the base;
  **3 passed** after `reference_patch.py`; region-selector smoke test passed
  **3/3**; guard/region suites **24 passed**.
- Wall time: **91.9 s**; model calls: 2 (plan + 1 edit); no repair; final trace
  written.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V36-T1 region fallback removal (harness) | pass | 2 | 76.3 s | none |

The model kept the `try/except` shape but removed the fallback and converted
the "full function" error into a clear region/statement message:

```python
except ValueError as exc:
    message = str(exc).lower()
    if "full function" in message:
        raise ValueError("Region or statement shape mismatch") from exc
    raise
```

The hidden suite passed on the first edit: full class and full method blocks
raise, the file stays untouched, and legitimate statement blocks still apply.

## Human-reviewed fix

The simpler reference form was applied to the live harness: the region branch
now calls `replace_region(...)` directly, with no `add_method` /
`replace_function` fallback.

- `tests/test_region_edit.py::test_region_full_function_falls_back` was
  rewritten as `test_region_full_function_is_rejected_without_touching_file`
  (the old test encoded the fallback that this gate removes).
- Two regression tests added to `tests/test_guards.py` for full class and full
  method blocks (clear error, file unchanged).
- Guard/region/task-graph/issue-finder suites: **37 passed**.

## Decision

- Record harness gate 1/1; real-issue tally unchanged at **13/30**.
- Do not reuse this task after changing the agent/model.
- Next: v37 real-issue gate on `chat_human.set_task_priority` /
  `set_task_tags` / `reschedule_task` (internal task dicts returned), now with
  explicit region-block rejection in place.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v36/results/summary.json`
- `data/cava_selfmaint_v36/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v36/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v36/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v36/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v36/run_gate.py`
