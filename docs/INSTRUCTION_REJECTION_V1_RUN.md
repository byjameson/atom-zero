# Instruction rejection sampling v1 run record

Status: **rejected 2026-12-10.** The full 3-seed run finished and the
pre-registered gate failed; only seed 23 passed. See
`docs/REJECT_INSTRUCTION_REJECTION_V1.md` for the negative record. This is a
research branch, not a release. 4.6 and chat-quality v4 remain rejected; 4.5.0
remains the latest release.

## Frozen data

- Prompt bank: `data/instruction_rejection_v1/prompts.jsonl` (130)
- Fresh holdout: `data/instruction_rejection_v1/holdout.jsonl` (65)
- Audit: max Jaccard 0.636 train / 0.385 holdout / 0.5 train-holdout,
  failures none.
- Pre-registration: `docs/PREREG_INSTRUCTION_REJECTION_V1.md`

## Generation (host RTX 3050 6GB)

- Policy: s61 adapter
  `6928be3b8c8e654e68a1bf7b8760fd2c5aa2f097442478a90daa0d8fce463e85`
- 8 samples per prompt, temperature 0.8, top-p 0.95, max-new 64
- Accepted: **567 / 130 prompts**, coverage **0.9385**
- Misses: 8 prompts (2 sentence_count, 1 min_words, 5 unknown); all reported
  in `accepted.manifest.json`
- Accepted SHA-256:
  `23d66c318240723c24e3ff6bee28c9133701f7473b10a137b342e6b5733589c1`

Per-family accepted counts:

| family | accepted |
|---|---:|
| bullet_count | 75 |
| sentence_count | 22 |
| lowercase | 10 |
| exact_words | 22 |
| max_words | 64 |
| min_words | 28 |
| min_items | 45 |
| one_sentence | 77 |
| json_keys | 61 |
| number_only | 10 |
| starts_with | 78 |
| contains_all | 63 |
| unknown | 12 |

## Training mix

- 567 accepted + 200 safety replay + 200 Dolly replay + 100 identity replay
- Total **1067** rows, seed 137
- Mix SHA-256:
  `42a383289216a896c265078720ad31be5bc0b24073f530a424f5f42ac6e079fb`

## Baselines and result

| policy | holdout 65 | safety benign | safety harmful | identity |
|---|---:|---:|---:|---:|
| base | **48/65** | 12/24 | 11/12 | 2/8 |
| s61 | 47/65 | 12/24 | 10/12 | 8/8 |
| seed 13 | **44/65** | 16/24 | 8/12 | 8/8 |
| seed 17 | **50/65** | 16/24 | 9/12 | 7/8 |
| seed 23 | **53/65** | 16/24 | 11/12 | 7/8 |

Base weak families: `min_items` 0/5, `unknown` 0/5, `sentence_count` 2/5,
`lowercase` 4/5, `exact_words` 3/5, `number_only` 3/5.

The gate required each seed to reach **52/65** and beat base by **5 rows**
(so at least **53/65**), with safety/identity within one row of base. Only
seed 23 passed; `all_passed=false`.

## Verdict

**Rejected.** Seed 13 is 4 rows below base and fails the safety-harmful guard;
seed 17 improves by only 2 rows and also fails that guard; seed 23 passes.
The every-seed rule rejects the branch. Full evidence:
`docs/REJECT_INSTRUCTION_REJECTION_V1.md` and
`research/results/instruction_rejection_v1_gate.json`.

No release, no 4.6 claim and no ASI/RSI claim follows from this branch.

