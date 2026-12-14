# RESULT: v56 7B formatter with call-graph localizer (1/3)

Status: **1/3**, inside the pre-registered `1-2/3` band. The call-graph
localizer reached the right helper, but one formatter attempt per candidate was
too strict for wrong-but-valid rewrites.

## Result

| repo | attempts | candidates tried | hidden |
|---|---:|---|---|
| `pathfinder` | 1 | `cheapest_direct` | **pass** |
| `cachekit` | 2 | `oldest_key` ×2 | fail |
| `csvtool` | 4 | `sum_column`, `parse_row`, `parse_amount` | fail |

- Transcript SHA-256:
  `b74d313331faeadf1e0b351e7a0f0cc46ee47bfe44fb30e4c4e90fa3a03430f5`
- Local copy: `data/terminal_tool_v56/rollout/`
- Localizer dry-run: cachekit → `oldest_key` (method helper), csvtool →
  `sum_column, parse_row, parse_amount`, pathfinder → `cheapest_direct`.
- The model was served by the same free Colab T4 7B endpoint; isolated
  `.verify_tests` verifier.

## Failure details

- `cachekit`: the 7B rewrote `oldest_key` as
  `min(entries, key=lambda item: item[1][1])`. `entries` is a dict, so the
  lambda receives a key string and raises `IndexError`. Both attempts made the
  same dict-vs-items mistake; the candidate list had no further entries.
- `csvtool`: all three candidates were edited but the visible suite stayed red;
  the 4-attempt budget ran out without a second try for `parse_amount`.

## Decision

- The call-graph localizer works; the missing piece is **retry budget per
  candidate** (the same function often needs a second attempt with the new
  error).
- v57 pre-registers 2 attempts per candidate and 6 total attempts on a fresh
  3-repo holdout. No rerun on v56.
- No release, capability, safety or ASI/RSI claim. TB 4.1.0 remains 0/3 and
  held out.
