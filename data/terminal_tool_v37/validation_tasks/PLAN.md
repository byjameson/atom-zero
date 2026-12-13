# v37 frozen validation plan

This directory is the fresh validation set for the v37 full tool-call
adapter. It is frozen before any v37 adapter training. The authoritative
hashes and counts are in `data/terminal_tool_v37/manifest.json`; this plan
must not be edited after the pre-registration is recorded.

## Tasks

| task | kind | prompt | success |
|---|---|---|---|
| `is_power_of_two` | code | Fix `is_power_of_two` in `buggy.py` so all tests in `test_buggy.py` pass. | completion marker and `pytest` exit 0 |
| `longest_common_prefix` | code | Fix `longest_common_prefix` in `buggy.py` so all tests in `test_buggy.py` pass. | completion marker and `pytest` exit 0 |
| `git-branch` | shell | Show the current branch name in the git repository. | final observed output contains `main` |
| `sort-by-size` | shell | Print the three largest files in the current directory, largest first. | first three file lines are `a.txt`, `b.txt`, `c.txt` in that order |

The code tasks ship `buggy.py`, `test_buggy.py` and `fixed.py`. Local checks:
the buggy version fails pytest and the fixed version passes. The shell tasks
ship `task.json` and an idempotent `setup.sh` fixture.

## Rollout protocol

Each task gets a fresh disposable Linux directory. The model receives the same
one-command-per-turn SYSTEM contract used by the v37 teacher collection:

- exactly one fenced `bash` command per turn, no other text;
- inspect and test before editing;
- use the real paths in the current directory;
- finish with `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT`.

Limits: greedy decoding, `max_new_tokens=192`, at most 8 turns, 30 second
command timeout. Every generated command is executed for real and its exit
code and output are fed back. A hidden `python -m pytest test_buggy.py -q`
runs after each code turn and is never shown to the model.

Code success requires both the completion marker and a passing hidden pytest
run at the end. Shell success is read from the final real command output:
`git-branch` must contain `main`; `sort-by-size` must list `a.txt`, `b.txt`
and `c.txt` in that order. A malformed turn, a missing completion marker, a
timeout or a test failure counts as a task failure.

## Evaluation

Run the same four frozen prompts against the v36 adapter (baseline) and, only
if training is authorized by the pre-registration, the v37 adapter. Use the
same order, prompt template, decoding settings and VM image. Record every turn
(raw model text, parsed command, exit code, output, hidden test state) in one
JSONL row per task.

The gate and the data-sufficiency condition are in
`docs/PREREG_TERMINAL_TOOL_V37.md`. The held-out benchmark is not used and must
not be rerun in this branch.

## Anti-contamination

The four names and prompts do not appear in the v33, v34, v35 or v36
manifests, validation files or v36 teacher task list. The manifest builder
rejects a name or full-prompt overlap. No held-out benchmark task text, cache
or command is present.
