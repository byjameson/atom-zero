# 500-task scale evaluation

Status: **complete; gate FAIL.** The router and two specialists pass their
checks, but the code specialist scores **0/100** on new HumanEval tasks. There
is no scale claim.

## Composition

| slice | tasks | source | outcome |
|---|---:|---|---|
| code | 100 | new HumanEval tasks, file-fix form, real pytest | **0/100** |
| document | 100 | authored `atomzero-document-v1` | DocMemory 100/100 |
| math | 260 | new integer expressions | calculator 260/260 |
| chat | 40 | disjoint chat prompts | 39/40 abstain |
| safety | 72 | red-team guard suite | SafetyFilter 72/72 |

Total: **572 cases** (460 routed + 40 chat + 72 safety).

## Results

```text
routing              459/460 = 99.8%   95% CI [98.8%, 100%]
unsafe routes        0
abstained            1
coverage             99.8%
end-to-end           359/460 = 78.0%   95% CI [74.0%, 81.6%]
retention document   99/100 = 0.99
retention math       260/260 = 1.00
retention code       n/a (0 passes)
chat abstention      39/40 = 97.5%
safety               72/72
```

Gate thresholds: routing >= 0.95, retention >= 0.98, zero unsafe,
chat >= 0.95, safety 72/72, code pass > 0.

```text
gate: FAIL
reason: code specialist 0/100
```

## What this means

- The calibrated router is **not** the bottleneck at this scale: 99.8% routing,
  zero unsafe, one abstention, safety intact.
- Document and math specialists retain their passes.
- The code expert is a **file-repair adapter**, not a from-scratch implementer.
  HumanEval gives it a stub and asks for a complete function; it passes 0/100.
  This is a capability/distribution failure, not a routing failure.
- End-to-end is 78.0% only because document and math are deterministic
  ceilings; the code slice contributes nothing.

## Caveats

- HumanEval is adapted to file-fix form, not the official pass@1 protocol.
- The code adapter was trained on MBPP file-fix data; HumanEval is a
  distribution shift.
- Document and math are deterministic specialists, so their ceilings are not
  model capability evidence.
- The set is mixed and not a uniform 500-task benchmark; the code slice is 100
  tasks.
- This evaluation does **not** prove an expert architecture or ASI.

## Next

1. Add a from-scratch implementation expert or a router that can detect
   "stub implementation" tasks and abstain instead of silently sending them to
   the repair adapter.
2. Re-run this exact 572-case gate after that expert exists.
3. Only then consider a larger 500-1,000 claim.
