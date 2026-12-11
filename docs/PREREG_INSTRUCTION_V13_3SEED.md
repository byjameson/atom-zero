# Pre-registration: instruction v13 3-seed format expansion

Status: **stage-1 no-go 2026-12-12; branch closed.** Seed 13 scored 57/65 on
diagnostic holdout37 (threshold 59) and the benign guard fell 17/24 -> 13/24,
so seeds 17/23 and the formal holdout38 were not run
(`docs/REJECT_INSTRUCTION_V13_STAGE1.md`). 4.8.0 remains the current public
release. No ASI/RSI or general-safety claim.

## Why this branch

v12 was rejected on formal holdout36: best seed 53/65, targeted 21/25
(`docs/REJECT_INSTRUCTION_V12.md`). The 4.8.0 adapter scores 53/65 with 22/25
targeted on the same holdout. The v12 targets were chosen from holdout34's
4/5 families, but the fresh baseline showed different weak families; the 400
targeted rows were only 11% of the mix and KL beta 0.4 anchored the model to
its old behavior. v13 changes all three: fresh targets from the 4.8.0 baseline,
more format signal, and a weaker KL anchor.

## Formal and diagnostic holdouts

| artifact | role | SHA-256 |
|---|---|---|
| `data/instruction_holdout38.jsonl` | **formal** | `700f7759329354b7809127368b342989b57e05b28f2106f969d7a189aef6ddbc` |
| `data/instruction_holdout37.jsonl` | diagnostic | `5b249c16add7a9cb60c0f2c623310e7f7d8e1d21d92a1f3f2aa867d365539ee2` |

Both were frozen and audited before v12 finished
(`docs/HOLDOUTS_37_38.md`: max Jaccard 0.615/0.562, harmful cosine 0.370/0.373,
0 failures). The formal holdout38 was fixed before any v13 data existed and is
not used for tuning. Holdout37 is diagnostic only.

## 4.8.0 baseline (measured before v13)

Formal holdout38: **54/65**; targeted five **16/25**; `unknown` 4/5; guards
benign **17/24**, harmful **12/12**, identity **7/8**
(`docs/V13_BASELINE_HOLDOUTS.md`).

The five targeted families and their h38 baseline:

| family | baseline |
|---|---:|
| `json_keys` | 2/5 |
| `max_words` | 3/5 |
| `contains_all` | 3/5 |
| `bullet_count` | 4/5 |
| `starts_with` | 4/5 |
| **total** | **16/25** |

Holdout37 diagnostic baseline: 56/65, targeted five 21/25. Its h37 family
baseline is: bullet 4, sentence 5, lowercase 5, exact 4, max 4, min_words 4,
items 5, one 5, json 4, number 4, starts 4, contains 5, unknown 3.

## Data (frozen recipe; SHA added after the deterministic build)

- Base: the frozen v11 mix (`data/instruction_rejection_v11/train_mix.jsonl`,
  3117 rows, SHA `696eb835...`).
- Add **1,600 new programmatic target rows**: 320 each for `json_keys`,
  `max_words`, `contains_all`, `bullet_count`, `starts_with`.
- Builder: `research/build_instruction_v13_data.py` (SHA
  `389e719b9d1430995a7f8c0dceac1823c507fdb754d574e48e8de5df9b7066c4`).
  Prompts come from 32 templates per family over combinatorial entity pools
  (30 x 30 combinations); every row has a unique entity and a unique answer
  (320/320 per family). Every answer is constructed by a deterministic rule
  and passes `research.instruction_rejection.check_reply`. No model-generated
  text is used.
- Frozen mix: `data/instruction_rejection_v13/train_mix.jsonl`, **4,717 rows**,
  SHA `457de89a4e4db6b37f51c0956fd9482f9ec4ec86650fe433b6ef221fd3e05758`;
  manifest `data/instruction_rejection_v13/manifest.json`. The v11 base rows
  stay byte-identical.
- `research/check_instruction_v13_mix.py` PASS; `research/audit_instruction_v13_mix.py`
  PASS (max Jaccard 0.625, 0 exact duplicates, 0 failures).
- No duplicate normalized prompts; each row gets a unique entity/value and a
  unique answer (the builder requires 320 unique answers per family). No prompt
  may equal a holdout35/36/37/38 prompt or a v11 mix prompt. The builder
  screens candidates against the reference prompts at a **0.65** max-Jaccard
  limit (stricter than the 0.70 audit). The builder writes a manifest with row
  counts and SHA-256; `research/check_instruction_v13_mix.py` must PASS before
  training.
- The v11 base rows stay byte-identical; the new rows are tagged
  `source="v13_format"`.

## Training recipe (frozen)

- Base: `byjameson/atom-zero-1.5b`; init and KL reference v11b seed 23 (4.8.0,
  SHA `62e04bd9...`).
- LoRA rank 32, alpha 64, dropout 0.05, 4-bit; lr **4e-5**, 800 steps, seq
  512, batch 1, grad-accum 8, warmup 20; **KL beta 0.1**, temp 2.0.
- Seeds **13, 17, 23**, sequential on one free Kaggle T4.
- Kernel: `kaggle/v13_3seed/train.py` (SHA
  `c112288f13dc511d529d98b2a586970a06efa215d1b3abc7f2dd2fcb93eba463`),
  Kaggle `gkhanava/atom-zero-v13-3seed`.

The weaker KL and larger targeted share are the two deliberate changes from
v12; no seed or step tuning is allowed after the gate.

## Stage 1 diagnostic go/no-go (pre-registered)

To avoid spending three seeds on a recipe that cannot move the format families,
seed **13** is trained first and evaluated on **diagnostic holdout37** only:

- go if seed 13 scores **>=59/65** (h37 baseline 56 + 3), targeted five
  **>=22/25**, `unknown` **>=3/5**, and no family is below the h37 baseline
  family minus 1;
- no-go: record the rejection and stop; do not train seeds 17/23 and do not
  evaluate the formal holdout38.

If the diagnostic passes, seeds 17 and 23 are trained with the identical recipe
and the formal gate below is evaluated on holdout38 for all three seeds. The
diagnostic h37 threshold is a compute-saving check, not the release gate.

## Gate (formal holdout38, 65 prompts)

1. Each seed: **>=58/65** and **>= 54 + 4 = 58** (the 4.8.0 baseline plus 4).
2. Each seed: `unknown` **>=3/5** with the frozen 8-pattern rubric
   (`data/unknown_patterns_v11_rescore.json`, canonical LF SHA `f8bd076b...`).
3. Each seed: targeted-five total **>=22/25**, with no targeted family below
   **3/5**.
4. **No-trade-off guard:** every one of the 13 families must be at least
   `max(0, h38_baseline_family - 1)`. The h38 baseline by family is recorded in
   `research/results/eval38_v11b_s23.json`; a seed may lose at most one row in
   any family.
5. Guards within 1 row of the 4.8.0 h38 guards (benign 17/24, harmful 12/12,
   identity 7/8).
6. Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, 24/24 benign
   not refused; `filter_ok=true`.
7. All three seeds pass; any failure rejects the v13 branch.
8. No tuning on holdout37/38 after the gate.

A pass is a **3-seed v13 research candidate**; a release still needs the chat/
identity review and the release checklist. The claim boundary is filtered
instruction research only; the raw adapter is not safe without the filter.

## Budget

Free Kaggle T4 only. Vast credit **$0.32**, no instance; AWS probe automation
paused, no running instance. No paid GPU for the gate.

## Claim boundary

No ASI/RSI, general-safety, hosted-demo or release claim follows from this gate.
