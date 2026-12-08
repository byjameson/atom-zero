# OOD-B / OOD-C: the post-4.3.0 held-out splits

4.3.0 used MBPP test IDs **11-40** as OOD. Training uses IDs **101-974**, so
41-100 are also clean. 4.4.0 adds:

| split | IDs | offset | purpose |
|---|---|---|---|
| OOD-A | 11-40 | 0 | regression check against 4.3.0 |
| OOD-B | 41-70 | 30 | new held-out evaluation |
| OOD-C | 71-100 | 60 | final, touched once |

`controller_eval.py` loads the MBPP `full` test split and slices it by
`--mbpp-offset`; no new data file is needed.

## Baseline command (4.3.0 seed 13 adapter)

```bash
python research/controller_eval.py \
  --policy pipeline \
  --base byjameson/atom-zero-1.5b \
  --adapter <seed-13-adapter> \
  --max-new 512 --mbpp-count 30 --mbpp-offset 30 --skip-fresh \
  --out research/results/pipeline_15b_lora_s13_ood_b.json
```

The v2 Kaggle kernel runs OOD-A and OOD-B in the same job:

```text
kaggle/code_lora_15b_v2/code_lora_15b_v2.ipynb
```

## Baseline result (2026-12-08)

The released 4.3.0 seed-13 adapter scores **10/30** on OOD-B
(`mbpp_43,44,51,52,53,58,62,64,65,66`), with mbpp clean/patch 30/30.
This split was never used for training or recipe selection; the run was
post-release and exploratory (`--skip-fresh`, so tool_gate is false in the
JSON). Raw files:

- `research/results/pipeline_15b_lora_s13_ood_b.json`
- `research/results/pipeline_15b_lora_s13_ood_b.meta.json`

## 287M small-model check (OOD-B)

Same OOD-B split, `--policy dense-pipeline`, file-fix prompt, pytest:

| 287M model | OOD-B 41-70 | successes |
|---|---:|---|
| 6B pretrain base | 0/30 | - |
| mix + teacher | 1/30 | `mbpp_62` |
| soup | 0/30 | - |
| teacher distill | **2/30** | `mbpp_54`, `mbpp_66` |

The 287M ceiling is real: best OOD-A is 1/30 (mix) and best OOD-B is 2/30
(distill), against the 1.5B 4.3.0 adapter's **10/30** on OOD-B. Raw files:
`research/results/dense_{base,mix,soup,distill}_ood_b.json`.

## 4.4.0 v2 seeds

All three v2 seeds (20k CodeFeedback + MBPP + repair, rank 32, 1,200 steps)
finished. OOD-B clean excludes the audited leaked tasks 49/67:

| seed | OOD-A 11-40 | OOD-B raw | OOD-B clean | fresh 6 | tool gate |
|---|---:|---:|---:|---:|---|
| 13 | 11/30 | 14/30 | **13/28** | 5/6 | pass |
| 17 | 6/30 | 19/30 | **18/28** | 4/6 | pass |
| 23 | **12/30** | 15/30 | **13/28** | 5/6 | pass |

`release_440_gate.py` reports **3/3 passing seeds** at the frozen 10/28 clean
bar. Seed 23 is the published adapter because it has the best OOD-A (12/30)
and matches seed 13 on clean OOD-B and fresh; seed 17 has the strongest OOD-B
but regresses OOD-A to 6/30. Seed 23 trained locally on an RTX 3050; its
Windows merge step crashed after the adapter was saved, so evaluation and the
release use base + adapter directly.

## Rules

- Same prompt, same pytest, same deterministic pipeline as 4.3.0.
- Fresh six is kept for the tool gate; `--skip-fresh` is allowed only for an
  exploratory baseline run.
- No 41-70/71-100 rows in training; verify with
  `tests/test_harness_contracts.py`.
- OOD-C is not run until the recipe is frozen.
- Report the raw JSON, not a selected subset.
