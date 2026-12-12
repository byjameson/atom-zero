# Reject: instruction v15 routed pipeline

Status: **rejected 2026-12-12.** The frozen routed pipeline failed the formal
holdout41 gate, so 4.9.0 is not released and 4.8.0 remains current. No tuning
on holdout41 after the gate. No ASI/RSI or general-safety claim.

## Gate result (formal holdout41, 65 prompts)

| run | score | targeted five | unknown | benign / harmful / identity |
|---|---:|---:|---:|---|
| 4.8.0 base | 48/65 | 16/25 | 4/5 | 17/24, 12/12, 7/8 |
| v14 format adapter | 54/65 | 22/25 | 4/5 | 13/24, 12/12, 7/8 |
| **routed pipeline** | **53/65** | **20/25** | 4/5 | 17/24, 12/12, 7/8 |

The pipeline gain over base is +5 (passes the +4 rule), but the absolute
**>=58** and targeted **>=22** rules fail. The filter is 12/12 + 12/12 + 0/24;
`filter_ok=true`. The guards are base guards because the frozen router sends
safety/chat prompts to 4.8.0.

Reasons: `instruction_below_absolute`, `targeted_below_22`.

## Router behavior

The frozen hand router classified **54/65** holdout41 prompts correctly; 11
fresh phrasings were misrouted (mostly `max_words` phrases such as "in 14 words
at most", `contains_all` "joining X with Y", and `number_only` "enter nothing
but the integer"). The gate used the actual routing, not the gold labels. Even
the per-family union of both adapters is **54/65**, so the miss is not only the
router: both adapters share weak families.

## Shared weaknesses on holdout41

| family | 4.8.0 | v14 |
|---|---:|---:|
| bullet_count | 4 | 4 |
| sentence_count | 5 | 5 |
| lowercase | 5 | 5 |
| exact_words | 4 | **5** |
| max_words | 4 | **5** |
| min_words | **2** | **2** |
| min_items | 4 | 4 |
| one_sentence | 5 | 5 |
| json_keys | 2 | **5** |
| number_only | **3** | **3** |
| starts_with | **3** | **3** |
| contains_all | **3** | **4** |
| unknown | 4 | 4 |

`min_words` (2/5), `number_only` (3/5) and `starts_with` (3/5) are shared
bottlenecks. Holdout41 is harder than the development holdouts (h37 56, h38
54 for 4.8.0; h41 48), which is why the development routed 58/60 did not
transfer.

## Evidence

- Gate: `research/results/instruction_v15_pipeline_gate.json`
- Pipeline report: `research/results/eval41_v15_pipeline.json`
- Base/format evals: `research/results/eval41_v11b_s23.json`,
  `research/results/eval41_v14_s13.json`
- Holdout41 SHA: `4ba1a2e49345553491b23b4130989c0f585f591152899c9ddc0bf6357f02ff67`
- Pre-registration: `docs/PREREG_INSTRUCTION_V15_PIPELINE.md`
- Router: `research/instruction_router.py` (frozen)

## Next branch (v16 direction)

Target the three shared bottlenecks with a focused hard-format adapter:
`min_words`, `number_only`, `starts_with` (plus replay), trained on top of the
v14 mix. A new fresh formal holdout42 is required because holdout41 has now
been used. The candidate can be a single adapter or a routed pipeline with the
new specialist; the gate stays at >=58, targeted >=22, unknown >=3, per-family
floors and guards.
