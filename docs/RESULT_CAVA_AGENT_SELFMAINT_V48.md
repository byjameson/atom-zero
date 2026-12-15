# RESULT: Cava Agent self-maintenance gate v48 - 1/1

Status 2026-12-15: the pre-registered v48 error-path gate observed **1/1**, the
"real fix passes" band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V48.md`). The run used
`research/gate_loop.py --run`, and the hidden test came from the drafting
column's first **accepted** draft (with human edits). The 14B repair passed on
the first edit. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `3bf4dc53`; one detached worktree under `tmp/cava_gate_v48/`.
- Orchestrator: `gate_loop.py --validate` returned
  `{"base_passed": false, "reference_passed": true, "verdict": "ok"}`.
- Drafting column: `gate_author --refine` reached `base-fail` on **round 0**
  (no repair needed). The draft was accepted in principle but human-edited: it
  used the default queue path and a dict as the topic. The reviewed bundle
  passed `--verify` (`verdict: ok`).
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  **Pinggy** tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 2 passed** on the base;
  **3 passed** after the reference.
- Wall time: **82.4 s** (task 71.2 s); model calls: 2 (plan + 1 edit); no
  repair needed.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V48-T1 ResearchQueue.add save-failure rollback | pass | 2 | 71.2 s | none |

The model's edit:

```python
try:
    self._save()
except OSError:
    self._reload()
    raise
```

It passed the hidden test, which injects `OSError`. The human-reviewed fix
catches `Exception` so any save failure (for example a JSON error) rolls back.

## Drafting-column measurement

| candidate | draft outcome | accepted | edits |
|---|---|---|---|
| v47 feedback | invalid (imports a nonexistent class) | no | human test |
| v48 research queue | `base-fail`, round 0 | yes | tmp_path + string topics |

Draft acceptance so far: **1/2 reach base-fail; 1/2 accepted with edits;
0/2 accepted unchanged.**

## Human-reviewed product fix

- `src/atomzero/research_queue.py`: the `_save()` call in `add` is wrapped; on
  failure the queue reloads from disk and re-raises.
- Regression test `test_research_queue_add_rolls_back_on_save_failure` added to
  `tests/test_real_issue_regressions.py`.
- Targeted tests: **54 passed** (research queue + regressions + gate author).

## Decision

- Record 1/1 as the v48 result; real-issue tally is now **21/33**.
- Do not reuse this task after changing the agent/model.
- The drafting column now has a repair loop and one accepted draft; it still
  needs a better prompt (isolated storage, correct signatures) to raise the
  unchanged-acceptance rate.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v48/results/summary.json`
- `data/cava_selfmaint_v48/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v48/hidden/test_t1.py` (human-edited draft)
- Reference: `data/cava_selfmaint_v48/reference_patch.py`
- Rejected/edited drafts: `tmp/gate_author/v48/`
- Runner: `data/cava_selfmaint_v48/run_gate.py`
