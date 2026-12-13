# PASS: v43 3B student + heredoc hint (strongest mixture)

Status: **passed** the pre-registered bar in
`docs/PREREG_TERMINAL_TOOL_V43_3B_HINT.md`: **6/7 marked successes**
(6/7 pytest, 7/7 markers, 0 turn-limits). Research-only; Terminal-Bench 4.1.0
was not run in this branch.

## Result on the frozen v40 holdout

| policy | marked | pytest | heredoc |
|---|---:|---:|---:|
| 1.5B v39 plain | 0/7 | 0/7 | 0/7 |
| 1.5B v39 + hint | 4/7 | 5/7 | 6/7 |
| 3B v41 plain | 1/7 | 1/7 | 0/7 |
| **3B v41 + hint** | **6/7** | **6/7** | **7/7** |

- Adapter: v41 3B, SHA
  `4af5a6a953c0ab8691311de5714458969c02bb6c4338f3b119ec6cdc10e70319`
  (private HF `v41_3b/`), trained on Colab T4: 300 steps, final loss 0.0163,
  1149 s, 291 tok/s.
- Hint: same text/SHA as v42
  (`8bb04e6e49e410052d68834b3e8177a86292ad1402a048bcdb9abd5828814963`).
- Transcripts: `data/terminal_tool_v43/rollout_3b_hint/transcripts.jsonl`
- SHA-256: `677c9fb91a82d61625bdecfb973ae03ac6dd3d6a3ec51a5b4aa25fe54cb597e2`
- Analysis: `data/terminal_tool_v43/rollout_3b_hint/analysis.json`

Every task rewrote the file with a quoted heredoc, then ran pytest twice and
emitted the completion marker in 4 turns. The single failure
(`capitalize_first`) still had 1 failing test after the rewrite.

## Mixture conclusion

The two ingredients are complementary:

- the **3B student** supplies enough Python repair capacity (plain 1/7 vs
  1.5B plain 0/7);
- the **heredoc expert hint** supplies the rewrite behavior neither student
  produced on its own (1.5B hint 4/7, 3B hint 6/7).

This is the first configuration that clears the pre-registered 4/7 holdout bar.
It is a 7-task synthetic repair holdout, evaluated once; it is not
Terminal-Bench and does not measure general capability.

## Next step

Per the v43 pre-registration, prepare a fresh **Terminal-Bench 4.1.0 diagnostic
rerun** on the frozen three-task baseline subset, with the 3B+hint policy and a
new pre-registration. No leaderboard or capability claim; the diagnostic only
tests whether the behavior transfers to the real harness.
