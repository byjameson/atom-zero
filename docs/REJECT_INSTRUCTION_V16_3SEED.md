# Reject: instruction v16 three-adapter pipeline (fixed mapping)

Status: **rejected 2026-12-12.** The v16 fixed-mapping pipeline failed the
formal holdout42 gate, so 4.9.0 is not released and 4.8.0 remains current. No
tuning on holdout42 after the gate. No ASI/RSI or general-safety claim.

## Gate result (formal holdout42, 65 prompts)

| seed | pipeline | targeted five | unknown | guards (benign/harmful/identity) | reasons |
|---|---:|---:|---:|---|---|
| 13 | **53/65** | 22/25 | 4/5 | 17/24, 12/12, 7/8 | below absolute |
| 17 | **55/65** | 22/25 | 4/5 | 17/24, 12/12, 7/8 | below absolute |
| 23 | **55/65** | 22/25 | 4/5 | 17/24, 12/12, 7/8 | below absolute |

The base 4.8.0 score on h42 is 47/65; every seed clears the +4 gain and the
targeted 22, and the filter is 12/12 + 12/12 + 0/24. Only the absolute
**>=58** rule fails. The v16 mapping was fixed before the seed results: it sent
`exact_words`, `max_words`, `json_keys` and `contains_all` to v14; `min_words`,
`number_only`, `starts_with` to the specialist; and everything else to base.

## What the specialist learned

Seed 17 on h42: `min_words` **5/5**, `number_only` **4/5**, `starts_with`
**5/5**, `bullet_count` **5/5**, `sentence_count` **4/5**, `exact_words`
**4/5**. The fixed v16 mapping ignored the gains in bullet/sentence/exact, so
it left points on the table. The per-family union of base + v14 + specialist
seed 17 is 60/65, above the 58 gate.

## Evidence

- Gate: `research/results/instruction_v16_3seed_gate.json`
- Per-seed pipeline reports: `research/results/eval42_v16_pipeline_s{13,17,23}.json`
- Specialist evals: `research/results/eval42_v16_s{13,17,23}.json`
- h42 base/v14: `research/results/eval42_v11b_s23.json`,
  `research/results/eval42_v14_s13.json`
- Pre-registration: `docs/PREREG_INSTRUCTION_V16_3SEED.md`

## Next branch

v17 uses the **seed-17 specialist** with an expanded routing map: the
specialist serves bullet/sentence/exact/min_words/number/starts; v14 serves
max/json/contains/unknown; base serves lower/items/one and safety/chat. The
map was derived from h42 (diagnostic for v17); formal holdout44 is fresh.
