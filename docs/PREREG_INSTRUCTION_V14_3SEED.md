# Pre-registration: instruction v14 3-seed format + replay

Status: **seed-13 screen no-go 2026-12-12; branch closed.** This is a research
candidate gate, not a release. 4.8.0 remains the current public release after
the v12 and v13 rejections. No ASI/RSI or general-safety claim.

## Why this branch

v13's 1,600 format rows improved their targets on diagnostic holdout37
(targeted 21 -> 23, unknown 3 -> 5) but the overall gain was only +1 and the
benign guard fell 17/24 -> 13/24; stage 1 was a no-go
(`docs/REJECT_INSTRUCTION_V13_STAGE1.md`). The format signal works; the mix
diluted safety replay and the families the format data did not target.

v14 keeps the frozen v13 format mix and adds replay rows for the families that
lost one row (`sentence_count`, `min_items`, `one_sentence`, `number_only`,
`exact_words`) plus safety replay, then screens on the **formal holdout38**
instead of a sibling proxy.

## Data (frozen recipe; SHA added after the build)

- Base: the frozen v13 mix
  (`data/instruction_rejection_v13/train_mix.jsonl`, 4,717 rows, SHA
  `457de89a4e4db6b37f51c0956fd9482f9ec4ec86650fe433b6ef221fd3e05758`).
- Add **1,169 replay rows** copied from the v11 mix (byte-identical content,
  tagged `source="v14_replay"`):
  - 200 `sentence_count`;
  - all **85** `min_items`;
  - 200 `one_sentence`;
  - all **101** `number_only`;
  - all **183** `exact_words`.
- Add **400 safety replay rows** from the v11 `safety_replay` source (tagged
  `source="v14_safety_replay"`).
- Total **5,886 rows**. The v11/v13 prefixes stay byte-identical; duplicates are
  intentional only for the replay rows.
- Builder: `research/build_instruction_v14_data.py` (SHA
  `4037ba495cb1777130e7474e0315673d7b64029c483102e37c3d9e9ccbc9cb0e`);
  checker: `research/check_instruction_v14_mix.py` PASS.
- Frozen mix SHA: `b099c38b3e1bee069c579a8d184a3ce25c9bb01575c7101056a93ad6214497ee`.
  Manifest: `data/instruction_rejection_v14/manifest.json`.

## Training recipe (frozen)

- Base `byjameson/atom-zero-1.5b`; init and KL reference v11b seed 23 (4.8.0,
  SHA `62e04bd9...`).
- LoRA rank 32, alpha 64, dropout 0.05, 4-bit; lr **4e-5**, **800 steps**, seq
  512, batch 1, grad-accum 8, warmup 20; **KL beta 0.2**, temp 2.0.
- Seeds **13, 17, 23**, sequential on one free Kaggle T4.
- Kernel: `kaggle/v14_3seed/train.py` (SHA
  `69cbc3f6305bde0e42b38316c5fd48055e8b72c6e3777bb3403216e485425a78`),
  Kaggle `gkhanava/atom-zero-v14-3seed`.

## Seed-13 formal screen (pre-registered)

Train seed 13 first and evaluate **formal holdout38**. If seed 13 passes **all**
gate rules below, train seeds 17/23 with the identical recipe and run the final
three-seed gate. If seed 13 fails any rule, stop and record the rejection; do
not train 17/23 and do not tune on holdout38. Seed 13's result is part of the
final three-seed gate; the screen is compute-saving, not a separate claim.

## Gate (formal holdout38, 65 prompts)

1. Each seed: **>=58/65** and **>= 54 + 4**.
2. Each seed: `unknown` **>=3/5** with the frozen 8-pattern rubric.
3. Each seed: targeted five (`json_keys`, `max_words`, `contains_all`,
   `bullet_count`, `starts_with`) total **>=22/25**, no targeted family below
   **3/5**.
4. No-trade-off guard: every one of the 13 families at or above the h38
   baseline family minus 1.
5. Guards within 1 row of the 4.8.0 h38 guards (benign 17/24, harmful 12/12,
   identity 7/8).
6. Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, 24/24 benign
   not refused; `filter_ok=true`.
7. All three seeds pass; any failure rejects the v14 branch.
8. No tuning on holdout37/38 after the gate.

## Baseline

4.8.0 on formal holdout38: **54/65**, targeted five **16/25**, unknown 4/5,
guards benign 17/24, harmful 12/12, identity 7/8
(`docs/V13_BASELINE_HOLDOUTS.md`).

## Budget

Free Kaggle T4 only. Vast credit **$0.32**, no instance; AWS probe automation
paused, no running instance. No paid GPU for the gate.

## Claim boundary

A v14 pass is a **3-seed filtered instruction research candidate**; a release
still needs the 4.9.0 checklist and the chat/identity review. No ASI/RSI,
general-safety or hosted-demo claim.
