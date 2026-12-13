# Pre-registration: v43 3B student + heredoc hint (mixture arm)

Status: **frozen before the run**. This combines the two arms that worked
separately: the 3B student (v41) and the scripted heredoc-hint expert (v42).

Terminal-Bench 4.1.0 remains held out; no rerun in this branch.

## Mixture

| component | value |
|---|---|
| learned policy | v41 3B adapter, SHA `4af5a6a953c0ab8691311de5714458969c02bb6c4338f3b119ec6cdc10e70319` |
| base | `Qwen/Qwen2.5-Coder-3B-Instruct`, 4-bit nf4 |
| scripted expert | heredoc rewrite hint (same text as v42) |
| hinted SYSTEM SHA-256 | `8bb04e6e49e410052d68834b3e8177a86292ad1402a048bcdb9abd5828814963` |

## Measurement

- Same seven frozen v40 holdout tasks
  (`03e410faa9803f900cb3952aaf10ab2a2e9d76ef2a2116a84d7b7e67914ca2e8`),
  no seed inspection, 8 turns, 30 s commands, greedy, hidden pytest.
- Success = completion marker + final pytest exit 0; unmarked pytest passes are
  reported separately.
- The run is executed **once**; transcripts:
  `data/terminal_tool_v43/rollout_3b_hint/`.
- Reference points: v39 plain 0/7, v39+hint 4/7 (5/7 pytest), v41 plain
  measured separately and frozen in `data/terminal_tool_v41/rollout_plain/`.

## Decision rule

- `N >= 5/7`: strongest mixture so far; prepare a fresh pre-registered
  Terminal-Bench diagnostic rerun on the 3-task baseline set.
- `N = 4/7`: tie with the 1.5B hint arm; run the portfolio (isolated copies,
  pytest selects) and prefer the cheaper member.
- `N < 4/7`: the 3B adapter does not transfer to this holdout; return to
  heredoc teacher data and the planner/formatter split.

No capability, release or ASI/RSI claim follows.
