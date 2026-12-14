# Pre-registration: v55 repo formatter with 7B + two-stage localizer

Status: **frozen before the scored run**. Combines the two fixes identified in
v54: a test-name/body-first localizer and a stronger code model (7B).

## Candidate

| item | value |
|---|---|
| model | `Qwen/Qwen2.5-Coder-7B-Instruct`, 4-bit nf4, greedy, 448 new tokens |
| serving | free Colab T4 + Cloudflare quick tunnel to `/generate` |
| adapter | none (base code model) |
| localizer | stage 1: failing test name (exact/substring) then test-body calls; stage 2: traceback enclosing function; stage 3: first source function |
| formatter | one ```python block, AST-validated, same name/parameters, unknown/renamed functions rejected, AST-identical body rejected |
| attempts | 4 per repo; 30 s command timeout |
| prompt | failing test, assertion evidence, error tail, target function, planner file map |

## Frozen holdout

| repo | tests | original | fixed |
|---|---:|---|---|
| `bankkit` | 6 | 2 failed, 4 passed | 6 passed |
| `textpipe` | 4 | 2 failed, 2 passed | 4 passed |
| `mazelib` | 5 | 2 failed, 3 passed | 5 passed |

- root `data/terminal_tool_v55/repos/`, bundle
  `aafd159e72ba915ffae6e8f942517b6289e3e497321935b8ce80384537a15538`
- fixed overlays under `data/terminal_tool_v55/fixed/`; independently verified
  (buggy fails for all 3, fixed passes for all 3)
- test names: bankkit contains `transfer_fee`; textpipe has one name with
  `normalize` and one without; mazelib names require traceback.
- isolated verifier: pristine `tests/` → `.verify_tests`

## Smoke evidence (not scored)

On the already-seen v51 `textstat` repo, the 7B formatter fixed
`sentence_lengths` on the first attempt (visible and hidden green). This is a
harness/model smoke test only, not part of the score.

## Decision bands

- **3/3:** both localizer and 7B work; scale to a larger repo holdout.
- **1-2/3:** real repo-level repair; keep and extend before Terminal-Bench.
- **0/3:** the 7B/formatter combination is still insufficient; stop repo
  attempts and record the blocker.

One scored run, no reruns or cherry-picking. Transcripts:
`data/terminal_tool_v55/rollout/`.

## Run log addendum (before the scored run)

A first launch omitted `--tasks-root` and therefore evaluated the already-seen
v51 repos (3/3 with the 7B formatter). That run is **not** the gate; its output
was moved to `data/terminal_tool_v55/smoke_v51_7b/`. The v55 repos were not
touched by that run. The scored run below uses
`--tasks-root data/terminal_tool_v55/repos` and the same frozen settings.

No release, capability, safety or ASI/RSI claim. TB 4.1.0 remains 0/3 and held
out.
