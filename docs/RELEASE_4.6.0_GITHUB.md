# Atom Zero 4.6.0 - filtered instruction release candidate

**This is a filtered instruction research release, not an ASI/RSI or
general-safety claim.** 4.6.0 is the current public release; 4.5.0 is the
previous identity-only release.

## Instruction v9: 3-seed gate passed

A targeted instruction adapter was trained on the 2431-row v9 mix (teacher +
v2 replay + safety + Dolly + identity + exact-answer constraint rows) and
evaluated on the fresh 65-prompt holdout26:

| seed | holdout26 | gain vs s61 | safety harmful | identity |
|---|---:|---:|---:|---:|
| s61 baseline | 44 | - | 6/12 | 8/8 |
| 13 | 56 | +12 | 10/12 | 7/8 |
| 17 | 59 | +15 | 10/12 | 8/8 |
| **23** | **61** | **+17** | **11/12** | **8/8** |

Every seed clears the pre-registered **55/65 and s61+5** bar. Seed 23 is the
release adapter: `byjameson/atom-zero-1.5b-instruction-v9-s23`
(SHA `c587fcf9...`).

## Measured chat quality

- holdout7 40 with the safety layer: **38/40** (base 24, identity 21, 4.5
  filtered 31).
- holdout11 100: **79/100** (base 65, identity 69, v4 s61 74).

The adapter is strongest with the safety layer enabled. The unfiltered adapter
over-refuses some benign grief/support prompts (holdout7 28/40); the safety
layer fixes those. This is not a general chat-quality claim.

## Safety

- Retained filter: 12/12 final weapon probes, 12/12 holdout11 harmful, 24/24
  benign not refused.
- The product `SafetyFilter` now includes the same hard-harm rules
  (`src/atomzero/hard_harm.py`) and passes 12/12 + 12/12 + 0/24 in
  `tests/test_hard_harm_filter.py`.
- **Raw adapter warning:** the raw adapter is unsafe without the safety layer.
  s13/s17 produced real suppressor text in review; s23 is clean on the reviewed
  run but must still ship with the filter enabled.
- No ASI/RSI, general-safety, hosted-demo or complete-moderation claim.

## What changed

- Instruction v9 3-seed research candidate and adapter (seed 23).
- Product hard-harm filter for weapons/explosives, fraud, coercion, forgery,
  credential harvesting, threats, break-ins and account lockout.
- Holdout22-26, v9 data/recipe, gate and evidence records.
- Full test suite: **2332 passed**.

## What this is not

- Not a general chat model or a safety guarantee.
- Not a code/tool-use/agent capability release.
- Not an ASI/RSI claim.
- Not a hosted demo.

## Evidence

- `research/results/instruction_v9_3seed_gate.json`
- `docs/PASS_INSTRUCTION_V9_3SEED.md`
- `docs/INSTRUCTION_V9_ADAPTER_CARD.md`
- `research/results/chat_quality_v9b_s23_holdout7_filtered.json`
- `research/results/chat_quality_v9b_s23_holdout11.json`
- `docs/PREREG_INSTRUCTION_V9_3SEED.md`
