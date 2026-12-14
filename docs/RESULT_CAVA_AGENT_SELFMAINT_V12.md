# RESULT: Cava Agent self-maintenance gate v12 - 0/1

Status 2026-12-15: the pre-registered v12 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V12.md`). The hidden tests
failed 1/3 on the base and passed 3/3 with the reference fix; the same fix
applied through the new region-edit path also passed 3/3; existing doc-memory
tests passed 34/34. The agent applied a region edit but produced invalid Python
and SQL. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `780114f3`; one detached worktree under `tmp/cava_gate_v12/`.
- Agent: `research/cava_function_agent.py` with task-graph prompt layer,
  `--replace-region`, diff/shape guards.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, Kaggle T4 x2, temperature 0,
  fresh pinggy tunnel.
- Preflight: `/health` and a short `/generate` returned `OK`.
- Reference proof: hidden tests **1 failed, 2 passed** on the base;
  **3 passed** after `reference_patch.py`; region-edit path **3 passed**;
  `tests/test_doc_memory.py` **34 passed**.
- Wall time: **103.1 s**. Model calls: 4. One run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V12-T1 legacy document kind filter | fail | 4 | 92.2 s | undefined `doc_meta.kind` and malformed SQL |

The region edit (`stmt:24`, the `if kind:` block) applied and passed the shape
guard. The generated block referenced `doc_meta.kind` (not a Python object) and
then dropped a closing `)` in the SQL string. Tests failed first with
`NameError: name 'doc_meta' is not defined` and then with
`sqlite3.OperationalError: incomplete input`. The repair returned the same
body and was rejected as `edit produced no change`.

## Interpretation

- The task graph and region edit path worked mechanically: the exact region
  was selected and replaced, and the whole method remained structurally valid.
- The shape guard cannot validate SQL string syntax or undefined names; those
  are semantic errors caught by the hidden tests.
- The repair loop did not recover: it resubmitted the same body.
- Across real-issue gates the tally is now **3/7** (v8 T2, v9 T2, v10 T1
  passed; v8 T1, v9 T1, v11 T1, v12 T1 failed).

## Decision

- Record 0/1 as the v12 result; no capability/ASI claim.
- Do not reuse this task after changing the agent.
- Next: try a stronger teacher (14B) or the verifier-guided multi-candidate
  search (`research/verified_search.py`) on new tasks; add lightweight checks
  for undefined names/SQL syntax if staying with the 7B model. Keep the fresh
  tunnel preflight.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v12/results/summary.json`
- `data/cava_selfmaint_v12/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v12/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v12/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v12/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v12/run_gate.py`
