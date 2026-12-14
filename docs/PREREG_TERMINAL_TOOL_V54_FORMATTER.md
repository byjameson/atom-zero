# Pre-registration: v54 constrained repair formatter (repo holdout)

Status: **frozen before the scored run**. The formatter was smoke-tested on
gridworld only; the official run covers all three frozen repos once.

## What changes vs v53

The model no longer emits shell commands. The harness:

1. Runs the deterministic planner/file map (failing tests, traceback targets,
   target source + failing test contents).
2. Selects the function that encloses the traceback line (or one named by the
   failing test).
3. Asks the 3B model for exactly one ```python fenced block containing the
   corrected function definition(s), same name and parameters.
4. Validates with `ast.parse`, rejects unknown functions/signature changes,
   and applies the replacement text deterministically.
5. Runs visible pytest; repeats up to 4 attempts with the new error.
6. Final score uses the isolated pristine `.verify_tests` verifier.

No `sed`/shell edits from the model are possible.

## Candidate and holdout (unchanged)

- `Qwen/Qwen2.5-Coder-3B-Instruct`, 4-bit nf4, greedy, 448 max new tokens
- adapter v41, SHA
  `4af5a6a953c0ab8691311de5714458969c02bb6c4338f3b119ec6cdc10e70319`
- repos `data/terminal_tool_v51/repos/`, bundle
  `30a52448945d5e1104be32aa6cfd1cf025034d4fde16579a28e7858c8da00553`
  (storekit, textstat, gridworld; 2 failing tests each; fixed overlay passes)
- attempts: 4 per repo; 30 s command timeout
- success = isolated `.verify_tests` pytest exit 0

## Smoke evidence (not scored)

gridworld: four valid python blocks were parsed and applied, but the model
repeated the same greedy `shortest_path` instead of BFS; hidden tests stayed
red. This is a capability signal, not a formatter error.

## Decision bands

- **>= 1/3 repos green:** constrained repair works; scale the formatter and
  repo holdout before any Terminal-Bench consideration.
- **0/3:** the 3B model cannot produce the required function even with a safe
  edit channel; repo repair needs a stronger model or a different decomposition.

One scored run, no reruns or task cherry-picking. Transcripts:
`data/terminal_tool_v54/rollout/`.

No release, capability, safety or ASI/RSI claim. TB 4.1.0 remains 0/3 and held
out.
