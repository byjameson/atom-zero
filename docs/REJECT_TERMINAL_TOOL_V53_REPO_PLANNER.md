# REJECT: v53 repo agent with planner/file map (0/3)

Status: **0/3**. The deterministic planner produced correct target files, but
the 3B repair policy still applied unrelated `sed` edits and looped. The
planner is necessary but not sufficient.

## Result

| repo | status | turns | planner targets | behavior |
|---|---|---:|---|---|
| `storekit` | turn_limit | 6 | `storekit/cart.py`, `storekit/checkout.py` | changed shipping 499→599 three times |
| `gridworld` | turn_limit | 6 | `gridworld/grid.py`, `gridworld/search.py` | changed the WALL constant, then `return None`→`0` |
| `textstat` | parse_error | 3 | `textstat/readability.py` | multi-`sed` attempt, then an empty/no-fence reply |

- Transcript SHA-256:
  `251f208ed5cc95b53a75331155325f6b522a5570abc4c1d806bb71e6bec5eb04`
- No markers, 0 green repos, isolated verifier (pristine `.verify_tests`).
- Local copy: `data/terminal_tool_v53/rollout/`

## What the planner got right

- Parsed the failing test node IDs and traceback source paths.
- Produced a compact file map and embedded the target module + failing test
  content in the prompt (planner text 2.1k-3.9k chars).
- `textstat` target was exactly the buggy module.

## Why it still failed

The 3B policy does not use the failing assertions to choose an edit. It emits a
plausible-looking literal change (shipping constant, wall constant, `None`→`0`)
and repeats it. The bottleneck is the repair policy, not missing context.

## Decision

- Planner/file-map stays as a harness feature for future models.
- The 3B model is not a repo-level repair agent; do not scale this branch or
  jump to Terminal-Bench.
- Next architectural options: a repair-specific constrained formatter
  (localize line + generate replacement), planner/executor with a stronger
  model, or retrieval of the failing assertion into an explicit edit target.
- No release, capability, safety or ASI/RSI claim. TB 4.1.0 remains **0/3**,
  held out.
