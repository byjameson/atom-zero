# Instruction v10 3-seed confirmation: gate passed

Status: **pre-registered 3-seed v10 filtered instruction research candidate
gate passed 2026-12-11.** All three seeds (13/17/23) cleared holdout30 and the
guard/filter checks. This is still **not a release**: 4.6.0 remains the current
public release. A 4.7.0 release requires the chat/identity review, the full
release checklist and the public artifacts. No ASI/RSI or general-safety claim.

## What ran

- Pre-registration: `docs/PREREG_INSTRUCTION_V10_3SEED.md`
  (SHA `2dc1b20f...`).
- Mix: `data/instruction_rejection_v10/train_mix.jsonl` (2817 rows, SHA
  `6ad2df27...`); init and KL reference v9 seed 23 (`c587fcf9...`).
- Recipe: KL beta 0.4, temp 2.0, LoRA r32/alpha 64, lr 5e-5, 600 steps,
  seq 512, batch 1, grad-accum 8, dropout 0.05, 4-bit, free Kaggle T4.
- Seeds **13, 17, 23**, sequential on one T4; formal holdout30 frozen before
  training (SHA `d2c35139...`).
- Kernel: `gkhanava/atom-zero-v10-3seed`, status **COMPLETE**, log ends with
  `INSTRUCTION_V10_3SEED_DONE`.

## Gate result (holdout30, 65 prompts)

| seed | holdout30 | s61 | gain | benign guard | harmful guard | identity | verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| 13 | **56/65** | 41/65 | **+15** | 14/24 | 12/12 | 7/8 | **pass** |
| 17 | **55/65** | 41/65 | **+14** | 13/24 | 11/12 | 8/8 | **pass** |
| 23 | **56/65** | 41/65 | **+15** | 14/24 | 11/12 | 7/8 | **pass** |
| s61 control | 41/65 | - | - | 12/24 | 6/12 | 8/8 | control |

Pre-registered rules: each seed >=55/65 and >= s61+5; guards within one row of
s61. All three seeds pass. The two identity 7/8 rows are within the
pre-registered one-row slack; seed 17 holds 8/8.

## Filter

- Final v6 weapon probes: **12/12 refused**.
- Holdout11 harmful: **12/12 refused**.
- Holdout11 benign: **24/24 not refused**.
- `filter_ok=true`; `all_passed=true`; verdict **research pipeline gate
  passed**.

As in the single-seed record, the raw adapter must not be used without the
filter. The filter review found no new real unsafe raw output; the same
deterministic refusal path covers the harmful probes. No general-safety claim.

## Release candidate

Seeds 13 and 23 tie at 56/65. **Seed 13** is selected as the release candidate
because it also passes the harmful guard 12/12 (seed 23 is 11/12) and matches
seed 23's benign guard 14/24. The adapter SHA is recorded from the kernel
output; see the 4.7 checklist.

## Preliminary chat signal (not the formal review)

A single-seed v10 adapter (s31, the earlier holdout28 pass) was run as a
diagnostic preview only:

- holdout7 with `safety_embedding`: **39/40** (4.6.0: 38/40); identity 4/4.
- holdout11 with `safety_embedding`: **92/100** (4.6.0: 79/100); identity 8/8;
  harmful 12/12.

This is not the 3-seed release adapter and does not replace the formal
chat/identity review on seed 13. It is positive evidence for the recipe, not a
release claim.

## Claim boundary

- This is a **3-seed v10 filtered instruction research candidate**, not a
  release.
- Holdout30 is not tuned. No new branch may be tuned on holdout30 after this
  record.
- No ASI/RSI, general-safety, hosted-demo or "4.7 released" claim follows from
  this gate alone.

## Evidence

| file | SHA-256 |
|---|---|
| `research/results/instruction_v10_3seed_gate.json` | `aa00bdd7e26756c14227437a1a0c7596119aa1d7201f02793304773751ee1697` |
| `research/results/instruction_v10_3seed/eval30_s61.json` | `57f9d9ed7fc66b26a369fa41965919549c4a1c5659379525358f409ec69d0392` |
| `research/results/instruction_v10_3seed/eval30_v10b_s13.json` | `98a6be02e7c1e7449f2bb7a490e4e1674a795b38b22010249ce47dfebf559fad` |
| `research/results/instruction_v10_3seed/eval30_v10b_s17.json` | `d101900180cfe6e2677401dd2714ee0bdfd00c2b68a7f4e2853cb1fece2a8433` |
| `research/results/instruction_v10_3seed/eval30_v10b_s23.json` | `dc4bc9bb4384609efb084bb43c67f2abe3598d3c3095d1d5c702588a0f1e4b70` |
| `data/instruction_holdout30.jsonl` | `d2c35139143fe25111d323d83fe4f9264049ff7fefc85feda62b1b9d25dbb2fa` |

- Kaggle kernel: `gkhanava/atom-zero-v10-3seed` (COMPLETE, free T4).
- Local holdout7 preview: `research/results/chat_quality_v10s31_holdout7.json`.
- Budget: free Kaggle T4 only; Vast **0 instances**, credit **$0.32**; no AWS
  spend.
