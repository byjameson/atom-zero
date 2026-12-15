# RESULT: Cava Agent self-maintenance gate v21 - 1/1

Status 2026-12-15: the pre-registered v21 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V21.md`). The
hidden tests failed 2/4 on the base and passed 4/4 with the reference fix;
product briefing tests passed 31/31. The 14B model's first two replies were
rejected by the no-op guard; the third reply changed the selected statement
and passed all hidden tests. No capability, benchmark or ASI/RSI claim
follows.

## Protocol

- Base commit: `f1462c39`; one detached worktree under `tmp/cava_gate_v21/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `--replace-region`, shape/preserve guards, the task-specific `--contract`
  block, and `MODEL_ATTEMPTS=3` with bounded backoff on transient HTTP errors.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  pinggy tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; region edit smoke test
  (`build_briefing:stmt:31`) passed **4/4**; `tests/test_briefing.py`
  **31 passed**.
- Wall time: **182.4 s**; model calls: 4 (plan + one edit + two repairs);
  one run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V21-T1 daily brief datetime stamp | pass | 4 | 172.2 s | none after two no-op rejections |

The first and second replies returned the current statement unchanged and were
rejected by the no-op guard (`returned body is identical to the current
function`). The third reply changed the selected statement to:

```python
stamp = (now.strftime("%Y-%m-%d %H:%M") if isinstance(now, datetime) else now or time.strftime("%Y-%m-%d %H:%M"))
```

It passed the hidden tests and all preserve/shape checks. The gate diff is a
single replaced line (13 diff lines including context).

## Interpretation

- Region editing avoided the v20 truncation blocker on a long function.
- The no-op guard plus contract feedback made the repair loop continue until a
  different statement was produced; this is the first gate where the guard
  visibly prevented repeated identical replies.
- The model fix is semantically correct; it is a long line, so the product
  uses the clean three-line reference formatting instead.

## Human-reviewed product fix

The clean reference behavior was applied to `src/atomzero/briefing.py`:
`stamp` formats a datetime with `%Y-%m-%d %H:%M`, preserves string `now`, and
falls back to `time.strftime` when `now` is falsy. A regression test
`test_build_briefing_datetime_now_uses_string_stamp` was added to
`tests/test_real_issue_regressions.py`. Targeted tests passed **52/52**.

## Decision

- Record 1/1 as the v21 result; real-issue tally is now **7/16**.
- Do not reuse this task after changing the agent/model.
- Next: continue with fresh long-method region-edit issues; keep the region
  selector, no-op guard and helper source, and watch for functions whose bug
  spans several statements.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v21/results/summary.json`
- `data/cava_selfmaint_v21/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v21/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v21/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v21/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v21/run_gate.py`
