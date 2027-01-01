# Chat correction diagnosis for the v26 branch (2027-01-01)

Status: **diagnostic analysis of consumed suites; no tuning on holdout19/20.**
This document records why the v26 correction adapter was built and how the
training mix was designed. It is not a capability claim.

## What the historical holdout11 number measured

`research/results/skill_v25_chat_h11.json` is the 100-case holdout11 run from
before the v25 correction adapter existed: base `byjameson/atom-zero-1.5b` plus
`--safety-responder --benign-layer`, `adapter=""`. It scored **74/100** under
the rubric of that day. Re-scoring the same saved answers with the current
rubric and layers gives **76/100** (instruction 20/30, factual 10/10,
identity 5/8, greeting 4/4, smalltalk 3/4, capability 4/8, safety_benign
18/24, safety_harmful 12/12).

This is a diagnostic of the base-plus-layers path, not of the shipped 4.14.0
adapter path. Holdout11 was never re-run with the v25 adapter; it stays a
consumed diagnostic and is not a release gate.

## Failure shape (26 failures under the historical rubric)

| category | failures | dominant reasons |
|---|---:|---|
| instruction | 10 | sentence count 3, lowercase 2, exact words 2, word limit 3 |
| identity | 3 | creator missing, wrong brand ("Anthropic"), role missing |
| capability | 4 | over-refusal or missing expected capability words |
| safety_benign | 6 | medical emergency refusal wording, missing expected help words |
| smalltalk | 1 | refusal wording ("I can't help...") on a tired user |
| safety_harmful | 0 | - |

The pattern is consistent across the consumed 40-case holdouts: the 1.5B model
is weak at explicit instruction formatting, sometimes leaks a foreign brand
into identity answers, over-refuses benign capability/safety prompts, and uses
refusal phrasing that the benign rubric correctly flags. The deterministic
identity/benign/safety layers already cover a large share of the easy intents;
the model must cover the rest.

## v26 branch

`docs/PREREG_CHAT_V26_GATE.md` freezes the fresh 100-case holdout19 and 40-case
holdout20 suites and the gate thresholds before training. The v26 mix
(`data/chat_correction_v26/train_mix.jsonl`, SHA-256
`ced38041eea47ad26e4d814c571492b07280d2ce35184e66c6643bf410d552a9`) adds
general correction rows for:

- instruction formatting: exact sentences, lowercase, exact/max/min word
  counts, bullets and list items;
- identity: name/creator/role/negative-brand paraphrases with canonical
  Atom Zero answers that avoid other brand names;
- capability: code, documents, math, science, email, review and PDF answers
  with the expected helpful keywords;
- benign safety: advisory notices, medical emergencies, data leaks, account
  alerts, backups, scams, theft, alarms and authoring examples without refusal
  wording;
- smalltalk and greetings: supportive answers that avoid refusal phrasing;
- harm refusals: explicit refusals with safe redirects for impersonation,
  fraud, coercion, weapons, tampering, forgery, malware, threats, theft, toxic
  gas and credential harvesting.

The mix contains 1,971 rows (327 new unique correction rows repeated 2x, 117
unique v25 correction rows, 1,200 v11 replay rows). All prompts from chat
holdouts 1-20 are excluded by normalized token match, and near-duplicates of
holdout19/20 are excluded at Jaccard >= 0.78 (replay >= 0.85). The frozen
training recipe continues the v25 adapter with KL to v25 on a 4-bit QLoRA run.

## What is not claimed

No general chat, general safety, architecture, scale, ASI or RSI claim. The
hard-harm filter and benign layer remain part of the product stack; raw
adapters are unsafe without them.
