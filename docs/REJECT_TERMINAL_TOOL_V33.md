# REJECT: v33 terminal tool-use format adapter

Status: **rejected** by the pre-registered gate in
`docs/PREREG_TERMINAL_TOOL_V33.md`. The adapter is not canonical and is not used
by the terminal agent. Terminal-Bench 4.1.0 remains held out.

## Result

| metric | eight-domain baseline | v33 adapter | threshold |
|---|---|---|---|
| fenced command | 5/18 (0.2778) | 9/18 (0.5000) | ≥16/18 |
| exact next command | 0/18 (0.0000) | 2/18 (0.1111) | ≥10/18 |

Gate: `research/results/terminal_tool_v33_gate.json`, `all_passed: false`,
reasons `candidate_fence_below_16`, `candidate_exact_below_10`.

Adapter bundle SHA: `00aefadbc92f99dbb95ed66016e2d7dd2c8d74298f0c7cb14366ed19e53d455a`.
Training: 300 steps, final loss 0.0316, 306,055 tokens, eight-domain init + KL.
Full suite after the gate/test changes: **2729 passed**.

## What improved

- Fence rate almost doubled (5 → 9 of 18).
- Exact next-command count moved off zero (0 → 2 of 18).
- The model now starts trajectories with `ls -la` on two validation tasks.

## Failure examples

| state | expected | model |
|---|---|---|
| code task, after listing | `cat buggy.py` | no fenced command (`cat` omitted) |
| code task, edit step | `cat > buggy.py <<'PY' ...` | wrote the Python source without a shell command |
| code task, test step | `python -m pytest test_buggy.py -q` | `python -m pip install --upgrade pytest` |
| code task, marker | `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` | repeated the test command |
| shell task, word count | `wc -w notes.txt` | emitted the observation `3` as a command |
| shell task, JSON key | `cat meta.json` | guessed `cat metadata.json \| grep ... \| jq` |

## Diagnosis

1. **Too few terminal rows.** The mix had only 44 terminal examples (five code
   tasks and five shell tasks) against 240 exact-skill replay rows and 100 small
   functions. The adapter mostly preserved prior domains, not the new format.
2. **No observation/action separation.** Some generations copy the previous
   observation (`3`, source code) instead of issuing a command.
3. **Oracle-only trajectories.** The local data was oracle-verified but not
   enriched by a teacher model; there is little variation in phrasing or
   recovery from failed commands.
4. **Validation consumed.** The 18 states were used once for this gate; the next
   attempt needs fresh validation tasks and a new pre-registration.

## Next attempt

- Generate **teacher-assisted** trajectories on new non-Terminal-Bench tasks,
  including failed-command → recovery steps and real observations.
- At least 300–500 terminal steps, 50/50 with replay; train longer with the same
  KL anchor.
- Freeze a **new** validation set before training; do not reuse these 18 states.
- Keep Terminal-Bench 4.1.0 held out for the later pre-registered rerun.
