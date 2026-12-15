# RESULT: Cava Agent self-maintenance gate v52 - 0/1

Status 2026-12-15: the pre-registered v52 error-path gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V52.md`). The model call
timed out before any edit; the bounded multi-gate unattended session then
stopped on the threshold. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `6f543efc`; one detached worktree under `tmp/cava_gate_v52/`.
- Orchestrator: `gate_loop --validate` and `gate_author --verify` both returned
  `verdict: ok` before the run.
- Unattended runner: `unattended_loop.py --gates v52,v53,v54 --threshold 0.8
  --max-failures 2`.
- Model: **Qwen2.5-Coder-14B-Instruct**, Pinggy tunnel with passing preflight.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V52-T1 FeedbackStore.reject status rollback | fail | 1 | 600.0 s | model read timeout before any edit |

Trace: baseline → plan → edit error
`RuntimeError: model request failed: The read operation timed out`. The tunnel
still answered `/health` afterwards, so this was a request-level timeout (240 s
per call), not a dead endpoint.

## Multi-gate unattended session

```json
{"ran": [{"gate": "cava_selfmaint_v52", "passed": false,
           "passed_tasks": 0, "total": 1}],
 "stopped_reason": "below-threshold", "pass_rate": 0.0,
 "wall_seconds": 615.6}
```

The threshold guard worked: after the v52 failure the session stopped and
**v53/v54 were not executed**. Their packages stay validated and unconsumed
for a later fresh-tunnel session.

## Human-reviewed product fix

The underlying bug is real, so the reference behavior was applied even though
the gate failed:

- `src/atomzero/feedback.py`: the `_save()` call in `reject` is wrapped; on
  failure the store reloads from disk and re-raises.
- Regression test
  `test_feedback_reject_rolls_back_on_save_failure` added.
- Targeted tests: **51 passed** (feedback + regressions).

`v53`/`v54` code paths were deliberately left untouched so their gates can
still be run on a clean base.

## Decision

- Record 0/1 as the v52 result; real-issue tally is now **23/34**.
- Do not reuse this task after changing the agent/model.
- v53 and v54 remain validated and unconsumed; run them next with a fresh
  tunnel.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v52/results/summary.json`
- `data/cava_selfmaint_v52/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v52/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v52/reference_patch.py`
- Runner: `data/cava_selfmaint_v52/run_gate.py`
- Session summary: `tmp/unattended_v52_v54.json`
