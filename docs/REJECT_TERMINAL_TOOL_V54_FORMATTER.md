# REJECT: v54 constrained repair formatter (0/3)

Status: **0/3**. The formatter works as designed (every model block parsed,
validated and applied), but the 3B model cannot produce the required fixes and
repeats the same wrong function. One localization error also appeared.

## Result

| repo | target function | attempts | apply errors | hidden |
|---|---|---:|---:|---|
| `storekit` | `checkout` (correct) | 4 | 0 | fail |
| `gridworld` | `shortest_path` (correct) | 4 | 0 | fail |
| `textstat` | `average_word_length` (wrong) | 4 | 0 | fail |

- Every attempt produced exactly one valid ```python block; AST checks passed;
  the replacement was written deterministically.
- `storekit` and `gridworld`: the model emitted the **same incorrect function**
  four times despite the updated pytest error (no correction).
- `textstat`: the traceback pointed into `average_word_length`, so localization
  chose it; the bug is in `sentence_lengths`. Even a safe edit channel cannot
  recover from the wrong target.
- Transcript SHA-256:
  `95dfa51674d7ce32a6570efd9b604b8c34d95427fff6f4310af0e523ea75613e`
- Local copy: `data/terminal_tool_v54/rollout/`

## Interpretation

The harness is not the blocker anymore:

- The model cannot synthesize BFS (`gridworld`) or the cart-level discount
  (`storekit`), repeating its first guess.
- Function localization from tracebacks is fragile when tests call multiple
  helpers; test names are a stronger signal (`test_sentence_lengths`).

## Decision

- Do not rerun the same 3B on the same three repos. The pre-registered band was
  `>= 1/3`; result is 0/3.
- Repo-level repair requires a stronger code model and/or a two-stage
  localizer (test name → function) before the formatter. Both are new branches,
  not more attempts on this holdout.
- The formatter, isolated verifier and planner stay as reusable harness parts.
- No release, capability, safety or ASI/RSI claim. Terminal-Bench 4.1.0 remains
  **0/3**, held out.
