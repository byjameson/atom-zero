# RESULT: Cava Agent self-maintenance gate v45 - 0/1

Status 2026-12-15: the pre-registered v45 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V45.md`). The hidden tests
failed 1/4 on the base and passed 4/4 with the reference fix; product job tests
passed 23/23. The model produced the **correct** deep-copy edit twice, but both
blocks used a double-closed fence that the harness parser turned into an empty
region. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `c94b1f0e`; one detached worktree under `tmp/cava_gate_v45/`.
- Orchestrator: `gate_loop.py --validate` returned
  `{"base_passed": false, "reference_passed": true, "verdict": "ok"}`; the run
  used `--run`.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  **Pinggy** tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 3 passed** on the base;
  **4 passed** after the reference; `tests/test_jobs.py` **23 passed**.
- Wall time: **107.0 s** (task 95.8 s); model calls: 3 (plan + 1 model + 1
  repair); final trace written.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V45-T1 JobReceipt payload aliasing | fail | 3 | 95.8 s | double-closed fence parsed as an empty block |

## Failure mode detail

Both raw outputs had the shape:

```
``` ```python
values = {key: json.loads(json.dumps(value)) for key, value in payload.items() if key in allowed}
``` ```
```

`_fenced_body` took the text between the **last two** fences (introduced for
the v41 double-opened form), which here is just `" "`, so
`extract_region_block` raised `empty region block`. The repair produced the
same shape and was rejected the same way. The model's code was correct.

## Post-hoc harness fix (human-reviewed)

`_fenced_body` now treats every adjacent fence pair as a candidate, strips a
leading `python`/`py` tag and picks the **longest non-empty** body. Replaying
the recorded v45 raw through `extract_region_block` now returns:

```
values = {key: json.loads(json.dumps(value)) for key, value in payload.items() if key in allowed}
```

Regression test `test_extract_region_block_handles_double_closed_fence` added
to `tests/test_guards.py`. Guard/region/repair-loop/gate-loop suites:
**36 passed**.

## Human-reviewed product fix

`src/atomzero/jobs.py`: `JobReceipt.from_dict` deep-copies accepted payload
values via the JSON round-trip (same form as the v31 `JobSpec` fix). Regression
test `test_job_receipt_from_dict_copies_nested_outputs` added to
`tests/test_real_issue_regressions.py`. Targeted tests: **78 passed**
(jobs + regressions + guards).

## Decision

- Record 0/1 as the v45 result; real-issue tally is now **18/33**.
- Do not reuse this task after changing the agent/model.
- The gate result stays a blocker even though the post-hoc parser fix explains
  it; the next gate (v46) will exercise the fixed parser.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v45/results/summary.json`
- `data/cava_selfmaint_v45/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v45/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v45/reference_patch.py`
- Runner: `data/cava_selfmaint_v45/run_gate.py`
