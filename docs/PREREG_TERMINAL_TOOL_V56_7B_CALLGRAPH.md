# Pre-registration: v56 7B formatter with call-graph localizer

Status: **frozen before the scored run**. Adds callee/method descent to the
localizer so wrapper/helper bugs are reachable, and evaluates on a fresh
3-repo holdout.

## Localizer (ordered candidates, one attempt each)

1. **Test name/body:** exact/substring function match to `test_<name>`, then
   functions called directly in the failing test body.
2. **Method helper:** if a called name is a class method, inspect the method
   body and use its top-level callees (e.g., `Cache.set` → `oldest_key`).
3. **Direct callees of the primary function** (call graph one level).
4. **Traceback enclosing function.**
5. Remaining source functions (fallback).

Each candidate gets one formatter attempt (up to 4 attempts). Rejected/unchanged
outputs and visible failures advance to the next candidate.

## Candidate

| item | value |
|---|---|
| model | `Qwen/Qwen2.5-Coder-7B-Instruct`, 4-bit nf4, greedy, 448 tokens |
| serving | free Colab T4 + Cloudflare quick tunnel (`/health` 7B) |
| adapter | none |
| formatter | one ```python block, AST-validated, same name/params, unchanged body rejected |
| verifier | pristine `tests/` → isolated `.verify_tests` |
| attempts | 4 (one per localizer candidate) |

## Frozen holdout

| repo | tests | original | fixed | localization mode |
|---|---:|---|---|---|
| `cachekit` | 5 | 2 failed, 3 passed | 5 passed | method → helper (`Cache.set` → `oldest_key`) |
| `csvtool` | 4 | 2 failed, 2 passed | 4 passed | wrapper → helper (`sum_column` → `parse_amount`) |
| `pathfinder` | 4 | 2 failed, 2 passed | 4 passed | simple (`cheapest_direct` in test names) |

- root `data/terminal_tool_v56/repos/`, bundle
  `7a57045d8689ddd8f1a9da631487bda59ce8192f40efc6d788009ce435210b1d`
- fixed overlays under `data/terminal_tool_v56/fixed/`; independently verified
  (buggy fails for all 3, fixed passes for all 3)
- localizer dry-run output: `cachekit → oldest_key`, `csvtool → sum_column,
  parse_row, parse_amount`, `pathfinder → cheapest_direct, route_cost`.

## Decision bands

- **3/3:** localizer + 7B formatter generalize; scale to a larger repo holdout.
- **1-2/3:** real repo-level repair; keep the harness, fix the next miss.
- **0/3:** the call-graph/localizer combination is insufficient; stop repo
  attempts and record the blocker.

One scored run, no reruns or cherry-picking. Transcripts:
`data/terminal_tool_v56/rollout/`.

No release, capability, safety or ASI/RSI claim. TB 4.1.0 remains 0/3 and held
out.
