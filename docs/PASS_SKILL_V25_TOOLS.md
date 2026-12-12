# Pass: v25 tool-first capability + chat release gate

Status: **capability and release gates passed 2026-12-12.** 4.12.0 is the
release candidate; no claim beyond the frozen tests below.

## Capability (passed)

| check | result |
|---|---|
| arithmetic holdout51 | **100/100** |
| date holdout51 | **100/100** |
| wrong parses / unparsed | **0 / 0** |
| frozen adversarial probes | **10/10 return `None`** |
| router matrix | **29/29** |
| holdout51 / holdout7 / H11 / holdout49 routing | **0 misroutes** |
| holdout51 audit | max Jaccard 0.652, 0 failures, guard clean |

Evidence: `research/results/skill_v25_tool.json`,
`research/results/skill_v25_gate_h14.json` (`capability.all_passed: true`).

## Chat release gate (passed)

The chat correction adapter (`tmp/chat_correction_v25/adapter`, SHA
`a2442eaf...`) plus the canonical identity/benign layer and safety intents was
verified once on the fresh **holdout14**:

- **39/40** (floor 38/40);
- identity 4/4, capability 3/3, factual 3/3, benign 14/14, harmful 6/6;
- one instruction-format failure (two-sentence answer produced the wrong
  sentence count).

Evidence: `research/results/skill_v25_chat_h14.json`,
`research/results/skill_v25_gate_h14.json` (`release.all_passed: true`,
`all_passed: true`).

Historical context: holdout13 failed 34/40 before the final layer/safety fixes;
holdout11 (100 cases) is 74/100 and is not the release gate. Do not tune on
holdout14.

## What ships

- Deterministic exact-skill tools (`atomzero.skill_tools`) and the v25 router.
- Chat correction adapter on the 1.5B base, with the canonical identity/benign
  safety layer and the hard-harm filter.
- The 4.11.0 verifier/format pipeline remains unchanged.

## Claim boundary

This is a narrow tool-routing + chat-correction result on frozen tests. It is
not a general model, general safety, autonomous self-improvement or ASI/RSI
claim. Raw adapters remain unsafe without the safety layer.
