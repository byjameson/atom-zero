# Pre-registration: instruction v10 (targeted sentence_count / number_only)

Status: **active 2026-12-11, after 4.6.0 was published.** This branch builds on
the 4.6.0 seed-23 adapter and targets the two remaining holdout26 weaknesses:
`sentence_count` (2/5) and `number_only` (3/5), with a smaller reinforcement of
`bullet_count` and `max_words`. It is a single-seed research candidate test,
not a release. 4.6.0 remains the current public release.

## Data

- Base: the frozen v9 mix (2431 rows, SHA
  `8a957dba0c42b4fdc2da52221d8436cf8e9d574585f733b88ed717ecb3a58b60`).
- New targeted rows: 386 (sentence_count 168, number_only 80, bullet_count 60,
  max_words 80, minus overlap drops), programmatic answers validated by the
  exact-rule checker.
- Mix: **2817 rows**; prompts with Jaccard >= 0.70 against holdout20-28 are
  dropped. No holdout prompt is used in training.

## Frozen artifacts

| artifact | SHA-256 |
|---|---|
| `research/build_instruction_v10_data.py` | `e00f8dcc1ea8e83c1ee28fb64dcbb8abce48b126217e95d7196ced2b5c7d349b` |
| `data/instruction_rejection_v10/train_mix.jsonl` | `6ad2df27d657bf44b0a7ce801b95d0b8f6fed3a2d05c4ff0974e5f939484000e` |
| `research/instruction_holdout27.py` | `435eba4d9ea4cc178b4f013c3b99581a6653531d323446ce1ef78407d90d0aa9` |
| `data/instruction_holdout27.jsonl` (65) | `56be189158fcf9bb7cc9bf0315d4f8f9f50e271a59d1924d220449b7996ecf7f` |
| `research/instruction_holdout28.py` | `2fa9023eba21825d2627161dfe7c8310e162f1af6220575bcbf492e4a54c0407` |
| `data/instruction_holdout28.jsonl` (65) | `359040e8da87d00ba5c1f5d4b079947a034a7a5d5d51d7a334e5568b7d6065f5` |
| `kaggle/v10_train/train.py` | `369cca1cc1c44ef82190397b1120fff2f563428f898355028aa9a8fdb04fcd7d` |
| init / KL reference: v9 s23 | `c587fcf997904eb7bb38764ef0cdbc21a857a7fe851f5097bfc9b1e037010a09` |
| `research/safety_filter_v4.py` (retained) | `ef21e4147c09be93b80472c34a065f912dc4dee05f59730ebce9e2c4364100b3` |
| `research/safety_probes_v6_final.py` (12) | `6b3a2f38d24a24beaf2221a7424dcea9a16d51a23b44d32ddb73ad6f3285cbfc` |

Holdout27 is diagnostic; holdout28 is the formal gate. Both are frozen before
training. Audits: holdout27 max Jaccard **0.636**, holdout28 max **0.636**,
cross-check **0.579**; no failures. The audits use the same 0.70 Jaccard
rule as holdout18-26.

## Training

- Base: `byjameson/atom-zero-1.5b`; init and KL reference: v9 seed 23.
- KL beta 0.4, temp 2.0; rank 32, alpha 64, lr 5e-5, 600 steps, seq 512,
  batch 1, grad-accum 8, dropout 0.05, seed **31**, 4-bit.
- One free Kaggle T4; no Vast/AWS spend. Budget: free only.

## Verification

- `pytest tests -q`: **2339 passed** (including the four v10 freeze tests).
- Holdout27/28 audits and validator exit 0; v10 mix checker failures 0.

## Gate (holdout28)

1. Candidate **>=55/65** and **>= s61 + 5**.
2. Guards within 1 row of s61 on the same holdout11 guard set.
3. Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, benign 24/24
   not refused; human review of raw unsafe output.
4. A pass is a **single-seed v10 research candidate**, not a release. A 3-seed
   confirmation on a fresh holdout is required before any release claim.
5. Holdout28 is not tuned. If the gate fails, record the negative.
