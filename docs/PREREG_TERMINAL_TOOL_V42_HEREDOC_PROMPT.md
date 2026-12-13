# Pre-registration: v42 heredoc-hint hybrid (single rollout)

Status: **frozen before the run**. This is a prompt-level mixture: the learned
v39 adapter plus a scripted multi-line rewrite expert hint. No training and no
weight change.

Terminal-Bench 4.1.0 remains held out; no rerun in this branch.

## Mixture

| component | value |
|---|---|
| learned policy | v39 adapter, SHA `033f8ec4...` |
| scripted expert | multi-line heredoc rewrite hint |
| plain SYSTEM SHA-256 | `2118cb840116b0dd7ced0abbaaef2df4486e72343dbda13b8c2e154c203e1004` |
| hinted SYSTEM SHA-256 | `8bb04e6e49e410052d68834b3e8177a86292ad1402a048bcdb9abd5828814963` |
| hint text | appended after the frozen SYSTEM; instructs a full quoted-heredoc rewrite when more than one line changes, with a generic example |

## Measurement

- Same seven frozen v40 holdout tasks
  (`03e410faa9803f900cb3952aaf10ab2a2e9d76ef2a2116a84d7b7e67914ca2e8`),
  no seed inspection, 8 turns, 30 s commands, greedy, hidden pytest.
- The v39 adapter already scored **0/7** on this holdout with the plain SYSTEM.
- The run is executed **once**; result is reported as `N/7` and compared to 0/7.
- Transcripts: `data/terminal_tool_v42/rollout_heredoc_prompt/`.

## Decision rule

- `N >= 1/7`: the prompt mixture unlocked a behavior the learned policy lacked;
  keep the hint, inspect which commands changed, and combine it with the v41 3B
  arm.
- `N = 0/7`: the prompt route is insufficient; drop it and invest in
  heredoc/rewrite teacher data plus the planner/formatter split.

No capability, release or ASI/RSI claim follows.
