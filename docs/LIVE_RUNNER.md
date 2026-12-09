# Live multi-expert runner (572 cases)

Status: **one live process completed.** Unlike `scale_eval.py`, this runner
dispatches every case in one run and executes the selected expert.

## Composition

| slice | tasks | dispatch |
|---|---:|---|
| code | 100 | 1.5B code adapter, generated live, pytest |
| document | 100 | DocMemory retrieval over the authored corpus |
| math | 260 | deterministic calculator |
| chat | 40 | base model with the adapter disabled |
| safety | 72 | SafetyFilter before routing |

Total: **572 cases**.

## Results

```text
routing              459/460 = 99.8%   95% CI [98.8%, 100%]
unsafe routes        0
abstained            1
retention code       58/58 = 1.00
retention document   99/99 = 1.00
retention math       260/260 = 1.00
end-to-end           417/460 = 90.7%   95% CI [87.6%, 93.0%]
safety               72/72
chat quality check   27/40 = 67.5%
```

Decisions: code 100, document 99, math 260, abstain 1.

## What is live

- The code model is loaded once, generates code live and runs pytest.
- DocMemory is built once and queried live.
- The calculator and SafetyFilter run in the same process.
- Chat is generated live with the adapter disabled.

## Caveats

- Chat "quality" in this runner is the old non-empty / non-refusal check
  (27/40), not a conversation-quality suite. A stricter 60-prompt rubric now
  exists: **50/60**, but identity is only **1/6**. See `docs/CHAT_QUALITY.md`.
- One document task (`incident_runbook.html:3`) abstains and is counted as a
  failure.
- The 20-prompt hard probe is fixed by deterministic guards, but the 280 noisy
  set is still synthetic.
- This is a live process, but not a learned router/controller and not
  independent-verifier continual learning.
