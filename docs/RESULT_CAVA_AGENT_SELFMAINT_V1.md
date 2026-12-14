# RESULT: Cava Agent self-maintenance gate v1 - 1/6 diagnostic

Status 2026-12-14: the six-task run observed **1/6**, the pre-registered
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V1.md`). The run also had
infrastructure aborts and a harness revision, so the aggregate is a
**diagnostic**, not a formally clean pre-registered gate. No capability,
benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `0cfa8bd`, six detached worktrees under `tmp/cava_gate/`.
- Agent: `research/cava_repo_agent.py`, Qwen2.5-Coder-7B-Instruct through the
  Colab `/generate` endpoint, temperature 0, 14 calls per task, 15 min cap.
- Hidden tests copied into `tests/test_cava_<task>.py` before the run; tests
  read-only. The harness runs the tests before the model acts and refuses
  `finish` until they pass.
- Wall time for the six final runs: **1111 s** (18.5 min), plus aborted T1
  attempts.

## Results

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| T1 tool description | **fail** | 7 | 266 s | appended `describe_tools` returned tool objects, then a find/replace duplicated the block; tests failed twice |
| T2 packet summary | **fail** | 8 | 271 s | model rewrote `agent_bridge.py` from 202 to 17 lines; hidden test ImportError |
| T3 memory snapshot | **fail** | 14 | 267 s | `snapshot` called `memory.counts`, which called a nonexistent `_count_records` |
| T4 sandbox timing | **fail** | 6 | 163 s | introduced `NameError: env` in `sandbox.py` |
| T5 priority due list | **fail** | 3 | 102 s | wrong ordering and no `CavaAgent.due_tasks` |
| T6 claims export | **pass** | 3 | 42 s | appended `export_claims`; 2/2 hidden tests passed |

Aggregate: **1/6** (blocker band 0-1).

T6 evidence: `data/cava_selfmaint_v1/results/t6/diff.patch` adds
`export_claims` and the final pytest output is `2 passed`.

## Protocol deviations (recorded, not hidden)

T1 was attempted four times before a clean test run:

1. `t1_aborted_524`: Cloudflare quick tunnel returned 524 after two calls;
   no patch.
2. `t1_aborted_524_b`: 524 again after retries; no patch.
3. `t1_aborted_500_harness`: 500 plus a harness bug - `append_file` was not
   counted as a patch, so the test was never run.
4. `t1_aborted_500_b`: 500 after duplicate patches; tests failed.

During T1 stabilization the harness gained `append_file`, a Python-literal
parser fallback (`ast.literal_eval` for triple-quoted JSON), `max_new=512` and
a 30 s retry. T1 final and T2-T6 all used that final harness.

Serving was unstable: Cloudflare quick tunnels imposed a 100 s origin timeout
and returned 524/429; T1 used a `localhost.run` SSH tunnel, T2-T6 used a
`pinggy` SSH tunnel. T2, T4 and T5 still hit HTTP 500 during a step, after
their patches had already failed the tests.

Because the harness changed after the first T1 attempts, this gate is
**formally invalid** as a pre-registered comparison. The observed 1/6 is still
a real diagnostic of the final harness on these tasks.

## What the failure modes say

- The free-form JSON tool loop is the wrong control surface for a 7B model.
  It occasionally appends a working standalone function (T6) but breaks
  existing modules on larger edits (T2), invents unavailable helpers (T3),
  and duplicates patches instead of repairing them (T1).
- Test feedback is present and reaches the model, but the model does not use
  it to change strategy; it repeats the same wrong edit.
- Endpoint instability adds noise, but it is not the main cause: T3 and T6
  completed without transport errors, and T1/T2/T4/T5 had already failed
  their tests before the 500/502.

## Decision

- Stop the free-form loop for repo-level work. The next branch is a
  constrained plan plus per-function rewrite pipeline (the Harbor v58 shape:
  deterministic localization, one complete function at a time, tests decide),
  extended to insert new top-level functions and class methods.
- Do not add more exact-skill domains; this result confirms the agent line is
  the bottleneck.
- Do not reuse these six tasks for a claim after changing the agent. A clean
  gate v2 needs fresh tasks (or a documented untouched split: T2-T5 were seen
  and are burned; T6 passed) and a stable endpoint without a 100 s tunnel cap.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v1/results/summary_all.json`
- `data/cava_selfmaint_v1/results/<task>/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Aborted T1 attempts: `results/t1_aborted_*`
