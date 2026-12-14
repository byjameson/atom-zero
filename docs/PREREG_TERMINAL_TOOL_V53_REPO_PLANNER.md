# Pre-registration: v53 repo agent with deterministic planner/file map

Status: **frozen before the run**. v51/v52 showed the 3B policy cannot locate
files or keep a repo map from raw scaffold output. This branch inserts a
deterministic planner stage before the repair turns.

## Planner (deterministic, no model)

Inputs: the four v52 scaffold outputs (`ls`, `find`, README, full `pytest -q`).

1. Parse `FAILED <test node>` lines → failing tests.
2. Parse `path.py:line:` traceback lines; keep source paths that exist in the
   `find` map and are not under `tests/`.
3. If no target, read the failing test file and resolve its imports to existing
   source files.
4. Take up to 2 target files; embed their `cat` output (2500 chars) and the
   failing test file (1500 chars) in the prompt.
5. Prompt section:

```
Planner findings (deterministic):
Repository files: ...
Test command: /home/byjameson/atom-zero/.venv/bin/python -m pytest -q
Failing tests: ...
Likely source targets: ...
Do not edit tests; fix the source modules.
--- <target> ---
<contents>
--- <test file> ---
<contents>
```

Planner commands are setup, not model turns. The model gets 6 turns
(10 total including the 4 scaffold steps).

## Candidate and holdout (unchanged)

- `Qwen/Qwen2.5-Coder-3B-Instruct`, 4-bit nf4, greedy, 192 tokens
- adapter v41, SHA
  `4af5a6a953c0ab8691311de5714458969c02bb6c4338f3b119ec6cdc10e70319`
- repos `data/terminal_tool_v51/repos/`, bundle
  `30a52448945d5e1104be32aa6cfd1cf025034d4fde16579a28e7858c8da00553`
  (storekit, textstat, gridworld; 2 failing tests each; fixed overlay passes)
- isolated verifier: pristine `tests/` → `.verify_tests` (test edits ignored)
- history in prompt: last 3 entries, 1500 chars

## Decision bands

- **>= 1/3 repos green:** the planner unlocks repo-level repair; scale the
  holdout before any Terminal-Bench consideration.
- **0/3:** blocker; repair needs a stronger planning/execution split, not more
  prompt context.

One run, no reruns or cherry-picking. Transcripts:
`data/terminal_tool_v53/rollout/`. No Terminal-Bench run or release; TB 4.1.0
remains 0/3.
