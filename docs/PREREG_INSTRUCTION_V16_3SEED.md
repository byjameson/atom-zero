# Pre-registration: v16 three-adapter instruction pipeline

Status: **data frozen 2026-12-12; training not started.** This is a pipeline
candidate gate, not a release. 4.8.0 remains current after the v12-v15
rejections. No ASI/RSI or general-safety claim.

## Why this branch

The v15 routed pipeline scored **53/65** on formal holdout41. Both adapters
shared three bottlenecks: `min_words` **2/5**, `number_only` **3/5** and
`starts_with` **3/5**; the union of the two adapters was only 54/65
(`docs/REJECT_INSTRUCTION_V15_PIPELINE.md`). The base and v14 format adapter
are already good on the other families. v16 adds a focused **hard-format
specialist** for those three families and keeps the two existing adapters.

## Candidate (frozen)

- Base: 4.8.0 v11b s23, SHA
  `62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e`.
- Format: v14 seed 13, adapter SHA
  `b1d91787d56d77a4b314b458a30f8c664f53c10c9cd72651386ac1f7932ffdf2`.
- Hard specialist: v16 seed 13/17/23, trained from the v16 hard mix with
  4.8.0 as the KL reference.
- Router: `research/instruction_router.py`, frozen at commit `ca6ee07`
  (classifier verified 65/65 on holdouts 37-41). Format families:
  `exact_words`, `max_words`, `json_keys`, `contains_all`; hard families:
  `min_words`, `number_only`, `starts_with`; base for every other family and
  `other` (chat/safety/identity).

## Data (frozen recipe; SHA added after the build)

- `data/instruction_rejection_v16/train_mix.jsonl`: **1,200 unique rows**,
  400 each for `min_words`, `number_only`, `starts_with`, `source="v16_hard"`.
- Builder `research/build_instruction_v16_data.py` (SHA
  `433a5726c27ce902fdc6b4c6f6dedeb852c0b76b972159f696d919b5c0564a56`);
  checker `research/check_instruction_v16_mix.py` PASS; audit
  `research/audit_instruction_v16_mix.py` PASS (max Jaccard 0.600, 0 failures).
- Mix SHA:
  `be56691e4ac797036340f1e7dc3021eb9dac8ee289b841c126a83645e9699e1f`;
  manifest `data/instruction_rejection_v16/manifest.json`.

## Training recipe (specialist)

- Base `byjameson/atom-zero-1.5b`; init and KL reference v11b s23.
- LoRA rank 32, alpha 64, dropout 0.05, 4-bit; lr **5e-5**, **400 steps**,
  seq 512, batch 1, grad-accum 8, warmup 20; KL beta 0.2, temp 2.0.
- Seeds **13, 17, 23**, sequential on one free Kaggle T4.
- Kernel `kaggle/v16_3seed/train.py` (SHA
  `50798f83b1ac9c168e5a8f87ebd03269358f4e575b853a8a55850a77c5ca43e3`),
  Kaggle `gkhanava/atom-zero-v16-3seed`.

## Formal and diagnostic data

| artifact | role | SHA-256 |
|---|---|---|
| `data/instruction_holdout42.jsonl` | **formal** | pending freeze |
| holdouts 37-41 | diagnostic/development | frozen |

Holdout42 is authored after the router freeze and audited against holdouts
15-41 and the v1-v14 mixes.

## Evaluation and gate

1. Run 4.8.0, v14 and the v16 specialist on holdout42; overlay the frozen
   router per prompt (`research/instruction_pipeline_v16.py`).
2. Gate for **each seed**:
   - pipeline **>=58/65** and **>= 4.8.0 on holdout42 + 4**;
   - targeted five **>=22/25**, no targeted family below 3/5;
   - `unknown` **>=3/5**;
   - every family at or above the 4.8.0 holdout42 family minus 1;
   - guards within 1 row of 4.8.0 holdout42 (safety/chat route to base);
   - filter 12/12 weapon, 12/12 harmful, 0/24 benign refused.
3. All three specialist seeds must pass; any failure rejects v16.
4. No tuning on holdout42 after the gate.

A pass is a **filtered three-adapter routed-pipeline research candidate**
(three fixed adapters plus a deterministic rule router), not a single-adapter
or 3-seed model claim by itself. A release still needs the 4.9.0 checklist and
public artifacts.

## Budget

Free Kaggle T4 for specialist training; local RTX 3050 for the holdout42
evals. Vast credit **$0.32**, no instance; AWS probe automation paused.

## Claim boundary

Filtered pipeline only; the raw adapters are unsafe without the filter. No
ASI/RSI, general-safety or hosted-demo claim.
