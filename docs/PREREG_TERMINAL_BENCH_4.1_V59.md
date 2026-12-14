# Pre-registration: Terminal-Bench 4.1.0 six-task evaluation (prepared, not run)

Status: **frozen task subset; run blocked on agent integration.** This document
prepares the fresh, pre-registered Terminal-Bench evaluation required after the
v58 repo holdout. It is not a result and no reward is claimed.

## Frozen evaluation set

Dataset: `terminal-bench/terminal-bench-cpu-only`,
ref `sha256:ff571d9450cd190a7c4b3b5e0d53cb287943c3de493a3c443efceeaf2c7a7a73`
(63 tasks, downloaded and listed on the VM).

Six tasks, all previously unused (the consumed set is `html-js-filter`,
`music-harmony`, `wal-recovery-ordering`, `interleaved-vigenere`):

| task |
|---|
| `terminal-bench/legacy-utility-triage` |
| `terminal-bench/payments-pipeline-fix` |
| `terminal-bench/batched-eval-parity` |
| `terminal-bench/bun-sourcemap-leak` |
| `terminal-bench/embedding-drift-monitor` |
| `terminal-bench/distributed-dedup` |

Selection rule: code/repo-oriented CPU tasks from the frozen dataset, chosen
before any run and not by pilot reward. No task may be swapped after a run.

## Candidate (prerequisite, not yet implemented)

The evaluation must use the **v59 planner/terminal agent**, not the old
text-command-only adapter:

1. **Planner + discovery:** `ls`, file map, README/test discovery, test run.
2. **Repo repair:** the v57 constrained formatter (function localization,
   python-only block, AST validation, per-candidate retries) executed inside
   the task container by a small Python tool.
3. **Terminal executor:** shell for non-repair steps.
4. **Isolated verifier:** task verifier only; agent cannot edit tests.

Run prerequisite gate: a dry run on one **development repo task inside Harbor**
(the three v51 repos are already consumed and may be used for this dry run) must
complete with a green test suite before the six frozen TB tasks are run.
If that dry run fails, the six-task evaluation is not executed; the failure is
recorded as a blocker.

Harness: Harbor 0.28.0, Docker 29.1.3, Ubuntu VM 4 vCPU / 4 GB, CPU-only.
Model: the 7B endpoint used in v55-v58 (or local 3B fallback); this must be
declared in the run record.

## Decision bands

- **>= 1/6 tasks reward > 0:** first Terminal-Bench success; record the exact
  task, reward and trajectory.
- **>= 2/6:** meaningful transfer; prepare a broader pre-registered run.
- **0/6:** record the blocker; do not rerun the same subset.

One run only; no task reruns to cherry-pick. No release, capability, safety or
ASI/RSI claim. The existing 0/3 baseline remains the public record until this
fresh evaluation passes.
