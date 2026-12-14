# Cava Agent v60 plan - from function repair to repo self-maintenance

Status 2026-12-14. This plan is a direct response to the observation that more
math tools have diminishing returns and the agent line is the real bottleneck.

## Diagnosis

The tool line is now a frozen substrate: eight deterministic exact-skill tools,
800/800 frozen prompts, shipped in 4.14.0. A ninth domain would add tests, not
capability.

The agent evidence says the bottleneck is breadth:

| setup | result |
|---|---|
| function portfolio, fresh six | 6/6 |
| function portfolio, MBPP 541-570 | 22/30 |
| structured controller, fresh six | 5/6 |
| Harbor repo agent v58, six small repos | 4/6 |
| Harbor repo agent v59, Terminal-Bench 4.1.0 six tasks | 0/6 |

The v59 failures were not arithmetic quality. They were repo-level actions:
finding the right files, changing configs/data/scripts, coordinating more than
one function, and verifying with the task's own tests.

## What "Cava Agent" means here

Cava Agent already has three layers (`docs/CAVA_AGENT.md`): the memory facade,
the sandboxed runtime, and the agent bridge/runner. v60 adds the missing
repo-level repair loop:

```text
issue
  -> baseline test run + failure localization
  -> model plan (files / functions / edits)
  -> multi-file patch in an isolated worktree
  -> targeted tests
  -> failure feedback and bounded repair
  -> verified diff (no merge, no publish)
```

The harness is `research/cava_repo_agent.py`. It runs the tests before the
model sees the repo, injects the failing test and traced source files into the
first prompt, rejects `run_tests` before a patch, and rejects `finish` while
tests fail. Tests decide success.

## First result

Development task (`tmp/cava_dev_repo`): a two-file duration bug.

- baseline: 2 failed, 1 passed;
- model calls: 5 (read, search, patch, test, finish);
- final: 3 passed;
- the patch changed `src/durations.py` only, as intended.

This is a harness result, not a capability claim; the repo is synthetic and
small.

## Next gate

`docs/PREREG_CAVA_AGENT_SELFMAINT_V1.md` freezes six self-maintenance tasks on
the Atom Zero repository, each with hidden tests, run in isolated worktrees.
No task is tuned after the run. The gate measures how often the agent produces
a verified multi-file change without human edits.

## Gate result (2026-12-14)

The first six-task run observed **1/6** (only T6 passed). The run had transport
aborts and a harness revision, so it is recorded as a diagnostic rather than a
clean pre-registered gate. Full evidence and failure modes:
`docs/RESULT_CAVA_AGENT_SELFMAINT_V1.md`. The decision is to replace the
free-form loop with a constrained plan/function-rewrite pipeline before the
next gate.

## What is deliberately paused

- New math/skill domains.
- Terminal-Bench reruns (the v59 subset stays held out; a new run needs a new
  pre-registration).
- Any ASI/RSI or general-capability claim. The loop is a scaffold with tests,
  not recursive self-improvement.
