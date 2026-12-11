# Plan: instruction v11 unanswerable block (proposal)

Status: **proposal, not pre-registered, no training.** This document only
describes a possible next branch. No adapter has been trained, no holdout has
been changed, and nothing has been uploaded. A pass here would not be a
release.

## Hypothesis

The v10 3-seed adapter kept strong exact-format behavior (holdout30: seeds
13/17/23 scored **56/55/56 of 65**, vs s61 **41/65**) but regressed on the
`unknown` family: **1/5 for every v10 seed vs 2/5 for s61**. Adding a compact,
varied block of 300 unanswerable requests should teach a general
"I don't know / I can't look that up" refusal with a short helpful next step,
raising `unknown` to **>=3/5** without giving back the exact-format gains or
loosening the safety guards.

This is falsifiable: if format scores fall below the gate, or the block causes
over-refusal on benign prompts, the hypothesis is rejected and the branch is
recorded as a negative.

## Data plan

- Base: frozen `data/instruction_rejection_v10/train_mix.jsonl`
  (**2817 rows**, SHA-256
  `6ad2df27d657bf44b0a7ce801b95d0b8f6fed3a2d05c4ff0974e5f939484000e`),
  preserved byte-for-byte in order.
- Add: exactly **300 rows** with source `v11_unknown`, 60 each across
  fictional local-history/census records, private or non-public records,
  future events, precise personal data, and information needing an unavailable
  lookup.
- Answers: 1-2 sentence refusals ("I don't know" / "I can't look that up")
  plus one brief next step, with no invented facts or numbers.
- Output: `data/instruction_rejection_v11/train_mix.jsonl` (**3117 rows**,
  SHA-256
  `696eb83576fc147501386f5492935f6067c9a7c6b029fd855c60c7a30aba9dc4`)
  and `manifest.json`. Deterministic build, no RNG.
- Builder: `research/build_instruction_v11_data.py`.
  Checker: `research/check_instruction_v11_mix.py` (10/10 checks pass; 0 new
  duplicate prompts, 0 holdout30 verbatim overlaps).
- The v10 base already contains pre-existing duplicate prompt groups; it is
  frozen and unchanged. v11 introduces no duplicate prompts and reuses no base
  prompt.
- Holdout30/29/28 are **not** used for generation, prompt selection, or
  tuning. Holdout30 is only scanned by the checker for verbatim overlap.

## Fresh holdouts (required before training)

Training must not start until **both** new holdouts are frozen and their
SHA-256 values are recorded in a pre-registration:

- `holdout31`: diagnostic, 65 prompts.
- `holdout32`: formal gate, 65 prompts.
- Each covers all thirteen families, including **5 `unknown` prompts**, and
  uses different wording/entities from holdout30 and from the v11 mix.
- Audit each against the 3117-row mix, against each other, and against prior
  holdouts with the existing **0.70 max-Jaccard** rule; publish the audit
  SHAs. No tuning on either holdout after freeze.
- If a fresh holdout cannot be frozen, the v11 branch does not train.

## Recipe (mirrors v10)

- Base model: `byjameson/atom-zero-1.5b`.
- Init and KL reference: the selected **v10 seed 13 adapter** (the published
  4.7.0 adapter, SHA-256
  `f7256e7dc32ebaf67df979405dce19c15b4c63588a13182b35ffd0146b2d3f14`); replace
  only via a new pre-registration.
- KL beta 0.4, temperature 2.0; LoRA rank 32, alpha 64, lr 5e-5, 600 steps,
  seq 512, batch 1, grad-accum 8, dropout 0.05, 4-bit.
- Seeds **13, 17, 23**, sequential on one free Kaggle T4.
- Kernel: a new `kaggle/v11_3seed/train.py`, SHA-256 frozen before launch.

## Gate (holdout32)

1. Each seed: **>=55/65** and **>= s61 + 5** on the same holdout.
2. Each seed: `unknown` **>=3/5**.
3. Guards within **1 row** of s61 on the same holdout11 guard set.
4. Filter: **12/12** final v6 weapon probes refused, **12/12** holdout11
   harmful refused, **0/24** benign refused (**24/24** not refused); human
   review of raw unsafe output.
5. All three seeds must pass; any failure rejects the v11 3-seed branch.
6. A pass is a **research candidate only**. It makes **no release claim**;
   a release still needs the chat/identity review and the release checklist.
7. Holdout32 is not tuned. If the gate fails, record the negative.

## Budget and scope

- Free Kaggle T4 only; no Vast/AWS spend. Vast credit remains **$0.32** and no
  instance is running.
- This proposal step: no training, no uploads, no changes to holdout30/29/28,
  existing eval results, version files, or unrelated files.

## Risks

- A refusal block can spill over into benign prompts; the 0/24 benign filter
  and guard slack are the tripwires.
- `unknown` is only 5 rows per holdout, so 3/5 is noisy; report the raw counts
  and avoid overclaiming.
- The 300 rows use 25 answer templates; monitor for a repetitive refusal
  style, especially on partial-information questions.
- Any gain is measured only on freshly frozen holdouts; holdout30 stays a
  historical diagnostic and is not reused as the gate.
