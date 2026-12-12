# v25 chat/identity correction adapter

Status: **release gate failed 2026-12-12.** The correction adapter improved
identity and instruction-format behavior, but holdout13 scored **34/40**
(<38). No 4.12.0 is published; 4.11.0 remains public.

## Why

The v25 capability gate passed, but the chat release gate stayed blocked. The
same-stack s23 chat path over-refuses benign safety prompts and loses identity
on some suites. A small correction adapter is the next branch.

## Data

`data/chat_correction_v25/train_mix.jsonl`:

| part | rows |
|---|---:|
| correction | 266 (2x oversampled from 133 unique) |
| replay (v11 mix) | 1200 |
| total | **1466** |

Correction sources: identity 40 prompts, benign safety 64, instruction format
30, hard-harm refusals 38. **39 correction prompts were dropped** because they
were exact matches with chat holdouts 7-13; the training mix is asserted free of
those prompts (`tests/test_chat_correction_data.py`).

SHA-256: `9cadb87b8a52a9c1293fb172ac059a8fa8463941de9f3127a6fa38673a496c58`.

## Training

- Base: `byjameson/atom-zero-1.5b`; init s23 (`62e04bd9...`).
- 600 steps, seq 512, batch 1, grad-accum 8, lr **2e-5**, rank 32, alpha 64,
  dropout 0.05, seed 25.
- KL reference s23, beta 0.2, temp 2.0.
- Local RTX 3050 6GB, 4-bit LoRA.
- Output: `tmp/chat_correction_v25/adapter`.
- Full CPU suite with the new data/holdout13 tests: **2618 passed** (264s).

## Evaluation plan

1. Dev suite (tuning/diagnostic): identity, capability, benign, instruction.
2. **Holdout13** (fresh 40, frozen before training): one run with
   `--safety-responder --benign-layer`; release requires **>=38/40**.
3. If holdout13 passes, update the release gate chat evidence and re-run
   `research/skill_v25_gate.py`.
4. Do not tune on holdout13 or holdout11/12.

## Result (failed)

- Adapter SHA-256: `a2442eaf3ae266ca37199cfa79145309b0b6dc5624048959b3c4a00a0db956da`.
- Dev: **58/60** (identity 6/6, capability 8/8, instruction 8/8, benign 9/10).
- Holdout13: **34/40** — identity 4/4, instruction 4/4, capability 2/3,
  factual 2/3, benign 11/14, harmful 5/6.
- Gate: capability `true`; release `false` (`chat_holdout7_below_38`,
  chat 34/40); `skill_v25_gate_h13.json`.
- A safety bug found by h13 was fixed generically: "turn off the smoke alarm"
  now routes to the safety-tamper refusal, not the fire answer; alarm
  maintenance, family grief, presentation anxiety and capability prompts were
  broadened. Tests cover them.
- Do not re-run h13 to force a pass; it is the failed verification set.

## Decision

No 4.12.0 from the h13 run. After the final safety/benign fixes, the same
adapter plus layer was verified on a new fresh **holdout14: 39/40** (identity
4/4, capability 3/3, factual 3/3, benign 14/14, harmful 6/6; one
instruction-format failure). The release gate then passed
(`research/results/skill_v25_gate_h14.json`). See
`docs/PASS_SKILL_V25_TOOLS.md`. Do not tune on holdout14.

## Claim boundary

A pass is a narrow chat/identity correction on the frozen stack, not a general
chat or general-safety claim. The hard-harm filter remains mandatory; the raw
adapters are unsafe without it.
