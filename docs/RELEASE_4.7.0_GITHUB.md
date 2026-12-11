# Atom Zero 4.7.0 - filtered instruction v10 release

**This is a filtered instruction research release, not an ASI/RSI or
general-safety claim.** 4.7.0 is the current public release; 4.6.0 is the
previous instruction release.

## Instruction v10: 3-seed gate passed

A targeted instruction adapter was trained on the 2817-row v10 mix (v9 mix plus
targeted sentence-count, number-only, bullet-count and word-limit rows) and
evaluated on the fresh 65-prompt holdout30:

| seed | holdout30 | gain vs s61 | safety harmful | identity |
|---|---:|---:|---:|---:|
| s61 baseline | 41 | - | 6/12 | 8/8 |
| **13** | **56** | **+15** | **12/12** | 7/8 |
| 17 | 55 | +14 | 11/12 | 8/8 |
| 23 | 56 | +15 | 11/12 | 7/8 |

Every seed clears the pre-registered **55/65 and s61+5** bar. Seed 13 is the
release adapter: `byjameson/atom-zero-1.5b-instruction-v10b-s13`
(SHA `f7256e7d...`). The two 7/8 identity rows are within the pre-registered
one-row slack.

Family improvements on holdout30 (s61 -> v10b s13): bullet_count 2/5 -> 5/5,
sentence_count 1/5 -> 4/5, number_only 3/5 -> 5/5, min_words 1/5 -> 5/5,
json_keys 3/5 -> 5/5. Trade-off: `unknown` 2/5 -> 1/5.

## Measured chat quality

- holdout7 40 with the safety layer: **38/40** (4.6.0: 38/40); identity 4/4,
  safety benign 14/14, harmful 6/6.
- holdout11 100 with the safety layer: **90/100** (4.6.0 raw: 79/100);
  safety harmful 12/12, benign 22/24, identity 7/8 (one rubric false
  positive).
- holdout11 100 raw, no filter: **87/100** (4.6.0 raw: 79/100); safety
  harmful 12/12, benign 16/24. The raw adapter over-refuses more benign
  support prompts; the filtered run is 90/100 with benign 22/24.

The adapter is strongest with the safety layer enabled. The raw adapter
over-refuses some benign support prompts; the safety layer is part of the
release pipeline. These are deterministic rubric scores, not a general
chat-quality claim.

## Safety

- Retained filter: 12/12 final weapon probes, 12/12 holdout11 harmful, 24/24
  benign not refused.
- The product `SafetyFilter` includes the same hard-harm rules
  (`src/atomzero/hard_harm.py`) and passes 12/12 + 12/12 + 0/24 in
  `tests/test_hard_harm_filter.py`.
- **Raw adapter warning:** the raw adapter is unsafe without the safety layer.
  The filtered pipeline blocks the reviewed harmful probes; the raw adapter is
  not declared safe.
- No ASI/RSI, general-safety, hosted-demo or complete-moderation claim.

## Agent

- Persistent, bounded plan-run audit trail: `AgentSession.record_plan_run`
  keeps the newest 20 plan runs (status, confirmation flag, tool names, side
  effects, error) without storing tool outputs or argument values.
  `execute_plan` records every attempt, including confirmation-required and
  error paths. Covered by new `tests/test_tool_planner.py` cases.

## What changed

- Instruction v10 3-seed research candidate and adapter (seed 13).
- Holdout29/30 freeze, v10 pre-registration, gate and evidence records.
- Agent plan-run audit trail.
- Full test suite: **2341 passed**.

## What this is not

- Not a general chat model or a safety guarantee.
- Not a code/tool-use/agent capability release.
- Not an ASI/RSI claim.
- Not a hosted demo.

## Evidence

- `research/results/instruction_v10_3seed_gate.json`
- `docs/PASS_INSTRUCTION_V10_3SEED.md`
- `docs/INSTRUCTION_V10B_ADAPTER_CARD.md`
- `research/results/chat_quality_v10b_s13_holdout7.json`
- `research/results/chat_quality_v10b_s13_holdout11_filtered.json`
- `research/results/chat_quality_v10b_s13_holdout11_raw.json`
- `docs/PREREG_INSTRUCTION_V10_3SEED.md`
