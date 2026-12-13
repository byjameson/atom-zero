# REJECT: v40 end-to-end rollout (v39 adapter)

Status: **0/7 tasks passed**, below the pre-registered 4/7 bar
(`docs/PREREG_TERMINAL_TOOL_V40_ROLLOUT.md`). Research-only; Terminal-Bench
4.1.0 remains held out and was not run.

## Result

| item | value |
|---|---|
| adapter | v39 (`033f8ec4...`) |
| holdout | 7 code-repair tasks, bundle `03e410fa...` |
| protocol | no seed inspection, 8 turns, 30 s commands, hidden pytest |
| passed | **0/7** |
| status counts | `turn_limit: 7` |
| marker seen | 0/7 |
| parse errors | 0 |
| format violations | 0 |
| transcripts | `data/terminal_tool_v40/rollout/transcripts.jsonl` |
| transcripts SHA-256 | `04ee599be3d5a1d14620f6f7a98e1ba9fb68db148153f3bf82ef560d3d03a742` |
| analysis | `data/terminal_tool_v40/rollout/analysis.json` |

Per-task pattern:

- Every task: `cat buggy.py` (1), then 4 `sed -i` inline edits and 3 pytest
  runs; the model repeats the same failing `sed` command 3 times.
- **No task used a heredoc rewrite** (`heredoc_tasks: []`), even where the fix
  requires changing a multi-line expression.
- No marker, because pytest never reached exit 0.
- Errors like `text.uppercase()` (not a Python API) and no-op `sed` patterns
  (`s/items[:-1]/items[:-1]/g`) show the policy is still guessing one-line
  substitutions, not reasoning about the test failure.

## What this means

The v39 next-command gate (10/20 exact) did not translate into end-to-end
repair ability. The 1.5B adapter has learned the inspection habit and the
format, but not multi-line code repair. This is a capability bottleneck, not a
format bottleneck.

## Mixed-expertise next branch

Per the standing rule, the next attack combines several angles instead of
repeating SFT on the same signal:

1. **Capacity:** train a 3B research student (Qwen2.5-Coder-3B-Instruct) on the
   same frozen v39 mix on a free Colab T4, then run the same 7-task rollout.
2. **Heredoc/rewrite data:** collect teacher trajectories that actually require
   and use `cat > buggy.py <<'PY'` rewrites, not only one-line `sed`.
3. **Planner/formatter split:** if 3B still fails, separate action selection
   from code generation and gate the planner.
4. Keep the v40 holdout frozen for adapter comparison; no tuning on it.

No capability, release, general-safety or ASI/RSI claim follows. Terminal-Bench
4.1.0 stays held out until a new pre-registered rerun.
