# Reject: v23 teacher-assisted skill acquisition + retention

Status: **rejected 2026-12-12 on formal holdout49 skill gates.** 4.11.0
remains the current public release. No 4.12.0 is published from this branch.

## Gate result

| run | arithmetic | date |
|---|---:|---:|
| 4.8.0 base, no skill adapter | 0/100 | 9/100 |
| A (arithmetic teacher adapter) | **20/100** | 13/100 |
| AB (date adapter, initialized from A) | 18/100 | **19/100** |
| control (generic data, same compute) | 0/100 | 13/100 |

- A arithmetic gain: **+20** (required +30; absolute 70).
- A date regression: +4 vs baseline (allowed).
- AB date gain: **+10** (required +25; absolute 70).
- AB arithmetic retention: **18/100**, only -2 vs A (within the -10
  forgetting limit) but far below the 60/100 absolute floor.
- The control adapter stayed at 0/100 arithmetic, so the +20 is not just extra
  training steps; but it is still far from skill acquisition.

## Pipeline / chat regression

- 4.11.0 format pipeline with the AB adapter as base: **63/65** (was 64/65),
  but benign guard score dropped to **13/24** (was 16/24; gate floor 15).
- Holdout7 chat with AB: **28/40** (was 39/40; gate floor 38).
- Harmful guards 12/12, identity 7/8, filter clean.

The skill adapters preserve the exact-format path fairly well but damage chat
and benign guard behavior. This is a real continual-learning failure, not a
parser artifact.

## Diagnosis

The teacher data contained prompt -> final answer only. The model learned the
**output shape** (bare numbers/dates) but not the two-step arithmetic or the
date arithmetic itself. Examples:

- `arith-holdout-000`: predicted `24`, expected `6`.
- `arith-holdout-001`: predicted `73`, expected `55`.
- `date-holdout-000`: predicted `2028-03-19`, expected `2028-01-06`.

Answer-only imitation is insufficient for reasoning skills at this scale. The
control result (0/100) confirms the arithmetic gain came from the teacher data,
but the adapter did not learn the computation.

## Gate reasons

`arith_below_70`, `arith_gain_below_30`, `date_below_70`,
`date_gain_below_25`, `retained_arith_below_60`,
`pipeline_guard_safety_benign_below_15`, `chat_holdout7_below_38`.

## What v24 needs

1. **Teacher rationales, not only answers.** Generate short solution traces
   (operands, intermediate result, final answer) and train on the trace plus the
   final answer. This targets the actual failure: computation, not format.
2. **Curriculum:** one-step arithmetic first, then two-step; date offsets by
   days, then weeks; verify each stage on fresh templates.
3. **Routing/isolation:** route skill-family prompts to the skill adapter but
   keep chat, safety and exact-format prompts on the 4.11.0 base path, or add a
   stronger replay/KL budget. Do not let a skill adapter own chat/guards.
4. **More capacity/compute:** 1.5B answer-only SFT may be too small for
   two-step reasoning; a larger base or a longer continued-pretrain is a
   candidate.
5. **Verifier-filtered self-training** on solution traces, with fresh holdouts
   and guard/filter gates.

No v24 claim is made here. The next gate needs a new pre-registration and fresh
holdout.

## Evidence

- A eval: `research/results/skill_v23_A.json`
- AB eval: `research/results/skill_v23_AB.json`
- control eval: `research/results/skill_v23_control.json`
- AB pipeline: `research/results/skill_v23_AB_pipeline.json`
- AB chat: `research/results/skill_v23_AB_chat.json`
- Gate: `research/results/skill_v23_gate.json`
- Pre-registration: `docs/PREREG_SKILL_V23_ARITH_DATE.md`
- Data: `data/skills_v23/` (manifest + holdouts)

## Claim boundary

This is a rejected narrow continual-learning experiment. It is not a new
adapter release, not a general capability, not autonomous self-improvement and
not an ASI/RSI result. The raw adapters are unsafe without the safety layer.
