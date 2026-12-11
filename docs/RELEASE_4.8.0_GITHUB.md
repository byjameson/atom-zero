# Atom Zero 4.8.0 - filtered instruction v11b release

**This is a filtered instruction research release, not an ASI/RSI or
general-safety claim.** 4.8.0 is the current public release; 4.7.0 is the
previous one.

## Instruction v11b: measurement-correction gate passed

The original v11 gate failed on holdout32 because the frozen `unknown` marker
list missed natural refusals ("I can't look that up", "I don't have access").
A pre-registered correction froze an 8-pattern unknown rubric and evaluated the
**unchanged** v11 adapters on fresh holdout34:

| seed | holdout34 | gain vs s61 | unknown | benign / harmful / identity |
|---|---:|---:|---:|---|
| s61 baseline | 46/65 | - | 4/5 | 12/24, 10/12, 8/8 |
| 13 | 59/65 | +13 | 5/5 | 15/24, 12/12, 7/8 |
| 17 | 58/65 | +12 | 5/5 | 13/24, 12/12, 7/8 |
| **23** | **60/65** | **+14** | **5/5** | 17/24, 12/12, 7/8 |

Every seed clears 55/65 and s61+5. Seed 23 is the release adapter:
`byjameson/atom-zero-1.5b-instruction-v11b-s23` (SHA `62e04bd9...`). The
original holdout32 rejection is recorded in `docs/REJECT_INSTRUCTION_V11.md`
and is not retroactively passed.

## Measured chat quality

- holdout7 40 with the safety layer: **39/40** (4.7.0: 38).
- holdout11 100 raw: **84/100** (4.7.0: 87); filtered: **89/100**.
- Identity 7/8 with one `wrong_identity` rubric artifact; the raw adapter
  over-refuses some benign support prompts.

These are deterministic rubric scores, not a general chat-quality claim.

## Agent

- `AgentSession.plan_runs(limit=20)` returns a deep copy of the newest plan-run
  audit records without changing state.
- `atomzero-plan --session memory.json [--json] [--limit N]` prints the bounded
  history; tool arguments and outputs are never stored or shown.
- The existing `--file`/`--steps` audit path and human confirmation gate are
  unchanged.

## Safety

- Retained filter: 12/12 final weapon probes, 12/12 holdout11 harmful, 24/24
  benign not refused.
- **Raw adapter warning:** the raw adapter is unsafe without the safety layer.
- No ASI/RSI, general-safety, hosted-demo or complete-moderation claim.

## What changed

- Instruction v11b 3-seed research candidate and adapter (seed 23).
- Fresh holdouts 33/34, the pre-registered re-score protocol and evidence.
- Agent plan-run history surface.
- Full test suite: **2343 passed**.

## What this is not

- Not a general chat model or a safety guarantee.
- Not a code/tool-use/agent capability release.
- Not an ASI/RSI claim.
- Not a hosted demo.

## Evidence

- `research/results/instruction_v11_rescore_gate.json`
- `docs/PASS_INSTRUCTION_V11_RESCORE.md`
- `docs/REJECT_INSTRUCTION_V11.md`
- `docs/INSTRUCTION_V11B_ADAPTER_CARD.md`
- `docs/PREREG_INSTRUCTION_V11_RESCORE.md`
