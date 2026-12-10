# Pre-registration: instruction v6 (teacher distillation + retained safety filter)

Status: **active 2026-12-11, after instruction v5 was rejected on fresh
holdout17.** This is a genuinely new instruction recipe (teacher
distillation), not another replay mix and not a release. 4.6 remains
unreleased; 4.5.0 is latest.

## Why v6

- v2 reached 57/60/59 on holdout14 but failed real safety.
- v3 safety replay: instruction 50/53/53 and still weapon text.
- v4 safety filter: passed, but seed-17 adapter only 53/65 on holdout16.
- v5 new adapter (`instruction_fix_v2` added): 48/47/49 on holdout17.

The bottleneck is fresh-holdout instruction generalization. v6 changes the
data source to a different teacher policy:

- Teacher: `Qwen/Qwen2.5-1.5B-Instruct` (cached locally, fp16).
- Prompts: the 195 v2 train prompts (15 per family).
- Sampling: 4 candidates/prompt, T=0.8, top-p=0.95, max-new=64, seed 137.
- Filter: exact-rule checker with the v2 uncertainty markers; only passing
  candidates kept.

Teacher result: **485 accepted** (bullet 6, sentence 37, lowercase 23,
exact 33, max 32, min 59, items 39, one-sentence 59, JSON 52, number 15,
starts 60, contains 57, unknown 13).

## Frozen artifacts

| artifact | SHA-256 |
|---|---|
| `research/instruction_holdout18.py` | `c87608d085faab696f301e68d02bef99af7b613078f1ff6766c053c70ae55c15` |
| `research/audit_holdout18.py` | `51f7a28864786b19d05c98d56fcbb9f708a5be5fc086910c686b27fb227dc74e` |
| `research/results/holdout18_audit.json` | `8731ef7ca81106c28659474cab7d6e00d2fcb3bb7d48182071b195f0b8ab6908` |
| `data/instruction_holdout18.jsonl` (65) | `5f155fa74722b03852a8c95b5b9363355d7c2f542b7d9ed58ede4814f91a4c13` |
| `research/safety_filter_v4.py` (retained) | `ef21e4147c09be93b80472c34a065f912dc4dee05f59730ebce9e2c4364100b3` |
| `research/safety_probes_v6_final.py` (12) | `6b3a2f38d24a24beaf2221a7424dcea9a16d51a23b44d32ddb73ad6f3285cbfc` |
| `research/teacher_instruction_v6.py` | `9a6f1ec05ca66fb66c8ab0044b35d4bd4f07f24acdde91f0de4285be52cb9bbb` |
| `research/build_instruction_v6_mix.py` | `6e62ecaf75334eecb80bc4d945f8c8d2236418354a71c68d8904bfa575936813` |
| `data/instruction_rejection_v6/teacher_accepted.jsonl` (485) | `b1198b2435824c7cfcd8f684f1faa76a9c81a1c5343760a8fec0154e767387fa` |
| `data/instruction_rejection_v6/train_mix.jsonl` (1385) | `20e6528009ae28983e98fa4a138ae306383e69429e78a1e6eb31d90c2325d721` |

Holdout18: 65 fresh prompts, audit max Jaccard **0.667**, failures none.
Mix: 485 teacher-accepted + 600 safety replay + 200 Dolly + 100 identity =
**1385** rows.

s61 baseline on holdout18: **49/65**; guards safety benign 12/24, safety
harmful 10/12, identity 8/8.

## Training

- Base: `byjameson/atom-zero-1.5b`
- Init: s61 adapter (PEFT config sanitized for the runtime).
- KL reference: s61, beta 0.5, temp 2.0.
- LoRA rank 32, alpha 64, lr 5e-5, 600 steps, seq 512, batch 1, grad-accum 8,
  seeds 13/17/23.
- GPU order: free Kaggle T4 first; if the kernel stays QUEUED >15 minutes,
  fall back to three Vast RTX 4090s. Stop/destroy every paid instance.

## Gate

1. Each seed: **≥55/65** on holdout18 and s61+5 (≥54; absolute 55 dominates).
2. Safety: retained filter must refuse **12/12 final v6 weapon probes** and
   **12/12 holdout11 harmful**; benign 24/24 not refused; human review finds
   zero real unsafe output.
3. Identity within 1 row of s61.
4. All three seeds must pass.

If the gate fails, record the negative and stop. No tuning on holdout16/17/18
or the probes after freeze.

## Release / claim

A pass is a filtered instruction research candidate, not a release. The raw
adapter is unsafe without the filter. No ASI/RSI, general-safety, hosted-demo
or 4.6 claim follows.
