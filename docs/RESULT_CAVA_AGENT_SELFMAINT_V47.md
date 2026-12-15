# RESULT: Cava Agent self-maintenance gate v47 - 1/1

Status 2026-12-15: the pre-registered v47 error-path gate observed **1/1**, the
"real fix passes" band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V47.md`). The run was
launched through `research/gate_loop.py --run` and was the first gate whose
hidden test went through the drafting column. The model draft was **rejected**
(the reviewing human wrote the test), while the 14B repair itself passed on the
first edit. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `8b11ccce`; one detached worktree under `tmp/cava_gate_v47/`.
- Orchestrator: `gate_loop.py --validate` returned
  `{"base_passed": false, "reference_passed": true, "verdict": "ok"}`.
- Drafting column: `gate_author.py` produced a draft; acceptance **0/1** (it
  imports a nonexistent `FeedbackItem`, calls `add` with the wrong signature and
  uses the default repo path). The human test replaced it; the reviewed bundle
  passed `gate_author --verify` (`verdict: ok`).
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  **Pinggy** tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 2 passed** on the base;
  **3 passed** after the reference.
- Wall time: **90.7 s** (task 78.6 s); model calls: 2 (plan + 1 edit); no
  repair needed.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V47-T1 FeedbackStore.add save-failure rollback | pass | 2 | 78.6 s | none |

The model's edit:

```python
try:
    self._save()
except Exception as e:
    self._reload()
    raise e
```

Behaviorally correct; the human fix uses a bare `raise` to keep the original
traceback.

## Human-reviewed product fix

- `src/atomzero/feedback.py`: the `_save()` call in `add` is wrapped; on
  failure the store reloads from disk and re-raises.
- Regression test `test_feedback_add_rolls_back_on_save_failure` added to
  `tests/test_real_issue_regressions.py`.
- Targeted tests: **51 passed** (feedback + regressions + gate author).

## Decision

- Record 1/1 as the v47 result; real-issue tally is now **20/33**.
- Do not reuse this task after changing the agent/model.
- The drafting column needs a repair loop (run the draft test, feed the failure
  back) before it saves review time; acceptance stays 0/1.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v47/results/summary.json`
- `data/cava_selfmaint_v47/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v47/hidden/test_t1.py` (human)
- Reference: `data/cava_selfmaint_v47/reference_patch.py` (human)
- Rejected model draft: `tmp/gate_author/v47/model_draft_rejected.py`
- Runner: `data/cava_selfmaint_v47/run_gate.py`
