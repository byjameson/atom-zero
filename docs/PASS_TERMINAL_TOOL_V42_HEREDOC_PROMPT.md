# PASS: v42 heredoc-hint hybrid (prompt + v39 adapter)

Status: **passed** the pre-registered mixture bar in
`docs/PREREG_TERMINAL_TOOL_V42_HEREDOC_PROMPT.md`: the plain v39 policy scored
0/7 on the frozen holdout; the hinted hybrid scored **4/7 marked successes**
(5/7 pytest passes). Research-only; Terminal-Bench 4.1.0 remains held out.

## Result on the frozen v40 holdout

| policy | marked successes | pytest passes | heredoc used |
|---|---:|---:|---:|
| v39 plain | 0/7 | 0/7 | 0/7 |
| **v39 + heredoc hint** | **4/7** | **5/7** | **6/7** |

- Transcripts: `data/terminal_tool_v42/rollout_heredoc_prompt/transcripts.jsonl`
- SHA-256: `b2fbc6fc7391713fac0370ab3dd364c3efa7e82f480f843760fa520d5181d676`
- Analysis: `data/terminal_tool_v42/rollout_heredoc_prompt/analysis.json`
- Protocol: no seed inspection, 8 turns, 30 s commands, greedy, hidden pytest,
  success = marker + final pytest exit 0.

Per task:

| task | status | heredoc | note |
|---|---|---|---|
| `capitalize_first` | turn_limit | yes | rewrite attempted, 1 test still failing |
| `drop_last` | passed | yes | sed loop, then full rewrite, marker |
| `find_index` | turn_limit | no | still sed guessing |
| `max_of_three` | passed | yes | rewrite after 2 sed tries, marker |
| `mean_ints` | unmarked_pass | yes | tests green but marker missing |
| `median_of_three` | passed | yes | marker |
| `product_of_list` | passed | yes | multi-line loop fix, marker |

The hint changed real behavior: 6/7 tasks attempted a quoted heredoc rewrite,
and the v39 adapter had never produced one in v40.

## Mixture interpretation

The useful mixture is **learned formatter + scripted rewrite expert**, not
output voting (majority vote of v37/v38/v39 was 8/20 exact, worse than v39's
10/20). The hint adds a behavior the adapter lacked; voting re-averaged
correlated policies.

## Caveats

This is a 7-task synthetic repair holdout, evaluated once. It is not
Terminal-Bench and does not measure general capability. No release, safety or
ASI/RSI claim follows. Terminal-Bench stays held out until a new, separate
pre-registration.

## Next mixture step

Combine the hint with the v41 3B student when its adapter finishes, and keep the
portfolio option (isolated copies, pytest selects) ready if the hint still
leaves 2-3 tasks failing.
