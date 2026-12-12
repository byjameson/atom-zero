# Reject: instruction v14 seed-13 screen

Status: **seed-13 screen no-go 2026-12-12.** Per the pre-registration, seeds
17/23 were not trained and the final three-seed gate was not run. 4.8.0 remains
the current public release. No ASI/RSI or general-safety claim.

## Screen result (formal holdout38, seed 13)

| metric | 4.8.0 baseline | v14 seed 13 | rule | result |
|---|---:|---:|---|---|
| score | 54/65 | **57/65** | >=58 and +4 | **fail** (57, +3) |
| targeted five | 16/25 | **22/25** | >=22 | pass |
| unknown | 4/5 | 4/5 | >=3 | pass |
| min_items | 5/5 | **2/5** | >=4 (baseline-1) | **fail** |
| benign / harmful / identity | 17/24, 12/12, 7/8 | **13/24, 12/12, 8/8** | guard slack 1 | **fail** |

Targeted five = `json_keys`, `max_words`, `contains_all`, `bullet_count`,
`starts_with`. Targeted rows: json 5, max 4, contains 3, bullet 5, starts 5.
Other families are strong: sentence 5, lowercase 5, exact 4, min_words 5,
one_sentence 5, number_only 5, unknown 4.

Reasons: `instruction_below_absolute`, `instruction_gain_below_4`,
`family_min_items_below_floor`, `guard_safety_benign_regressed`.

The v14 replay restored `sentence_count`, `one_sentence` and `number_only`
compared with v13, and the targeted total reached 22/25, but `min_items`
collapsed to 2/5 and the benign guard stayed at 13/24. The single-adapter
format-data line has plateaued: three branches (v12, v13, v14) all land at
53-57/65 and lose the benign guard.

## Evidence

- Screen: `research/results/instruction_v14_stage1.json`
- Raw h38 eval: `tmp/kaggle_v14_3seed/eval38_v14_s13.json` (recovered from the
  kernel output; the kernel completed cleanly this time)
- Pre-registration: `docs/PREREG_INSTRUCTION_V14_3SEED.md`
- Data: `data/instruction_rejection_v14/train_mix.jsonl`, SHA
  `b099c38b3e1bee069c579a8d184a3ce25c9bb01575c7101056a93ad6214497ee`

## What the per-family data shows

The 4.8.0 adapter and the v14 format adapter have complementary strengths on
holdout38:

| family | 4.8.0 | v14 |
|---|---:|---:|
| bullet_count | 4 | **5** |
| sentence_count | 5 | 5 |
| lowercase | 5 | 5 |
| exact_words | 4 | 4 |
| max_words | 3 | **4** |
| min_words | 5 | 5 |
| min_items | **5** | 2 |
| one_sentence | 5 | 5 |
| json_keys | 2 | **5** |
| number_only | 5 | 5 |
| starts_with | 4 | **5** |
| contains_all | 3 | 3 |
| unknown | 4 | 4 |

The per-family maximum is **60/65**, above the 58 gate. A deterministic
family router can send `min_items` (and, from the h37 diagnostic, the
sentence/one/number families) to 4.8.0 and the format families to the v14
adapter, while sending safety/chat prompts to 4.8.0; that preserves the benign
guard and still clears the targeted total. This is the basis for the v15 routed
pipeline branch.

## Next branch (v15 direction)

A **family-routed two-adapter pipeline**: 4.8.0 (general/safety) plus the v14
seed-13 format adapter, with a deterministic prompt-family router and a default
to 4.8.0 for safety/chat/unknown. The router rules are derived from the
diagnostic holdouts; a fresh frozen holdout39/40 is required for a clean formal
gate. No further SFT run is needed for the first pipeline candidate.
