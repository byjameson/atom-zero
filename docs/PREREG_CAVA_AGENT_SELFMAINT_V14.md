# Pre-registration: Cava Agent self-maintenance gate v14

Frozen 2026-12-15, before the v14 hidden tests are authored and before any v14
run. v1-v13 tasks are not reused. This is a focused **real-issue** gate on a
long method with the 14B teacher and the region/fallback path.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  method/region prompts, `--replace-region` (full-def fallback), `--require-new`
  and the AST/shape completeness guard.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v14_<task>.py` before the run and
  read-only.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, a **fresh** pinggy tunnel started immediately before this
  run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V14-T1 grounded_answer empty-hits refusal

Repair the first statement region of `grounded_answer(...)` in
`src/atomzero/doc_memory.py` (selector `stmt:1`).

Current defect: with `hits=[]` (no retrieved source), `grounded_answer` still
returns `refused=False`, `sources=[]`, `evidence=[]` and the text
"I found these notes..." even though there are no notes.

Required behavior:

- When `hits` is empty, return a refusal result before gate/answerability
  processing:
  - `refused` is `True`,
  - `reason` is `"no_hits"`,
  - `sources` and `evidence` are empty lists,
  - `confidence` is `retrieval_confidence(query, [])`,
  - `text` is a non-empty refusal message,
  - `gate` is an empty dict.
- With `max_context_chars` set and `hits=[]`, the same refusal applies.
- Non-empty hits keep the existing gate, answerability, budget and evidence
  behavior.
- The region replacement must be valid statements, and the whole function
  must keep its parameters, return paths and final return.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
