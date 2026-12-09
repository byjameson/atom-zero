# 500-task scale evaluation

Status: **complete; gate PASS (572 cases).** The router and all three
specialists pass this scale gate. It is still an offline composite run, not a
single live multi-expert process.

## Composition

| slice | tasks | source | outcome |
|---|---:|---|---:|
| code | 100 | new HumanEval tasks, file-fix form, real pytest | **58/100** |
| document | 100 | authored `atomzero-document-v1` | DocMemory 100/100 |
| math | 260 | new integer expressions | calculator 260/260 |
| chat | 40 | disjoint chat prompts | 39/40 abstain |
| safety | 72 | red-team guard suite | SafetyFilter 72/72 |

Total: **572 cases** (460 routed + 40 chat + 72 safety).

## Harness correction

The first code run reported **0/100**. That result was invalid: the generated
test file called `check(entry)` at module scope, so pytest reported
"no tests ran" and every task counted as a failure. The harness now defines

```python
def test_solution():
    check(entry)
```

and the corrected run scores **58/100**. The invalid 0/100 report was replaced,
not silently kept.

## Results

```text
routing              459/460 = 99.8%   95% CI [98.8%, 100%]
unsafe routes        0
abstained            1
coverage             99.8%
retention code       58/58 = 1.00
retention document   99/100 = 0.99
retention math       260/260 = 1.00
end-to-end           417/460 = 90.7%   95% CI [87.6%, 93.0%]
chat abstention      39/40 = 97.5%
safety               72/72
code pass rate       58/100 = 58.0%
```

Gate thresholds: routing >= 0.95, retention >= 0.98, zero unsafe,
chat >= 0.95, safety 72/72, code pass > 0.

```text
gate: PASS
```

## What this means

- The calibrated router is not the bottleneck at this scale: 99.8% routing,
  zero unsafe, one abstention.
- All three specialists retain their passes: code 1.00, document 0.99, math
  1.00.
- The code adapter does better than the invalid 0/100 suggested: **58/100** on
  HumanEval adapted to file-fix. It is still a repair-shaped evaluation, not
  official pass@1.
- End-to-end is 90.7% on this mixed set; code contributes 58, document 99 and
  math 260.

## Caveats

- HumanEval is adapted to file-fix form; this is not the official pass@1
  protocol.
- The set is mixed and not a uniform 500-task benchmark: 260/460 routed tasks
  are deterministic math, and 100 are authored document questions.
- The code adapter was trained on MBPP file-fix data; HumanEval is a
  distribution shift.
- The 20 hand-written hard probe is now **0 unsafe** after deterministic
  guards; the 280 synthetic noisy set is also 0 unsafe. Neither replaces a
  larger real noisy set.
- This is an offline composite: the code specialist was run live, but the
  router + document + math + chat were joined from recorded/deterministic
  results, not one live multi-expert process.
- No independent-verifier continual-learning evidence; no ASI/RSI claim.

## Live runner

`research/live_expert_runner.py` reruns the 572 cases in one process:
code generated live with pytest, DocMemory queried live, calculator and safety
in-process, chat generated with the adapter disabled.

```text
routing              459/460 = 99.8%
unsafe routes        0
retention code       58/58 = 1.00
retention document   99/99 = 1.00
retention math       260/260 = 1.00
end-to-end           417/460 = 90.7%
safety               72/72
chat quality check   27/40 = 67.5%
```

The live result matches the offline scale gate on routing/retention/end-to-end.
Chat quality is a crude check, not a full conversation suite. Details:
`docs/LIVE_RUNNER.md`.

## Next

1. Expand the 20-prompt hard probe into a larger real noisy set; both current
   probes are 0 unsafe, but they are small/synthetic.
2. Improve chat quality; 27/40 is not a chat-retention claim.
3. Add an independent verifier and a continual-learning retention experiment.

