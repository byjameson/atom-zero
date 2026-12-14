# PASS: v44 1.5B self-distillation from the 3B+hint policy

Status: **passed** the pre-registered gate in
`docs/PREREG_TERMINAL_TOOL_V44_DISTILL.md`: **6/7 marked and 6/7 pytest**
(thresholds 5 and 6). The 1.5B product model now matches the 3B research policy
on the frozen holdout.

## Result on the frozen v40 holdout

| policy | marked | pytest | heredoc |
|---|---:|---:|---:|
| 1.5B v39 plain | 0/7 | 0/7 | 0/7 |
| 1.5B v39 + hint | 4/7 | 5/7 | 6/7 |
| 3B v41 plain | 1/7 | 1/7 | 0/7 |
| 3B v41 + hint | 6/7 | 6/7 | 7/7 |
| **1.5B v44 + hint** | **6/7** | **6/7** | **7/7** |

- Adapter SHA-256:
  `4d0becffcd9e8855b5c027c8c008b3fff16c22fc3d431cae34bfb9dd0618ec7b`
- Training: 300 steps, final loss 0.0043, 1,824 s (208 tok/s), batch 1 x
  grad-accum 8, init/KL v39, seed 75, free Colab T4.
- Adapter archived privately under `v44_1p5b/`.
- Transcripts: `data/terminal_tool_v44/rollout_hint/transcripts.jsonl`
- SHA-256: `c7b9db9059ef04ba8d048841bd2d6d81fefe2614402d075c6769b282716426ce`
- Analysis: `data/terminal_tool_v44/rollout_hint/analysis.json`

Per task:

| task | status | turns | heredoc |
|---|---|---:|---:|
| `capitalize_first` | passed | 8 | yes (3 rewrites, then green) |
| `drop_last` | passed | 5 | yes |
| `find_index` | passed | 4 | yes |
| `max_of_three` | passed | 4 | yes |
| `mean_ints` | passed | 4 | yes |
| `median_of_three` | turn_limit | 8 | yes (not green) |
| `product_of_list` | passed | 4 | yes |

All seven tasks attempted a full heredoc rewrite. The single miss is
`median_of_three`, where the policy kept rewriting without reaching a green
pytest within 8 turns.

## What transferred

The 3B teacher solved 11/12 fresh multi-line v42 tasks. Its 46 executed steps
were distilled into the 1.5B student together with the v39 setup/terminal rows
and the usual replay (mix 340 rows, SHA
`083960d220de63eeef1d2191511b0fb508c0809f19c3b64ef74637f7981e7b56`).
The 1.5B student learned the rewrite → test → marker loop, not just the
commands: it fixes `capitalize_first` after three attempts and verifies every
success with pytest.

## Scope

Seven synthetic code-repair tasks, evaluated once, with a pre-registered
threshold. Not Terminal-Bench, not a general-capability measurement. No
release, safety or ASI/RSI claim.

## Next step (from the pre-registration)

Freeze a **larger fresh holdout** (new tasks, not v40/v42/v44 training data) and
measure the v44+hint policy there before any benchmark step.
