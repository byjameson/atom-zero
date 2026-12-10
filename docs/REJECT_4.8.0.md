# 4.8.0 rejection record

Status: **rejected on 2026-12-10.** No 4.8 release, no adapter publication,
no capability claim. 4.5 remains the latest release.

## Candidate

- Fresh R48 repair-mix candidate, pre-registered in `docs/PLAN_4.8.0.md`.
- Data: `byjameson/atom-zero-47-repair-mix/r48.jsonl`,
  SHA-256 `9742f47a8391b2b6d7c39b57b2790bb2eb0c1c8d7562b4881a265785bb2ff673`
  (20,425 usable base + 954 canonical + 858 true repair = 22,237 rows).
- Recipe: base `byjameson/atom-zero-1.5b`, rank 32, alpha 64, 1,200 steps,
  seq 512, batch 1, grad-accum 8, lr 1e-4, warmup 20, dropout 0.05.
- Seeds: **29, 31, 37**, fixed before training.

## Gate

Every seed had to pass raw OOD-A >=9/30, clean OOD-B >=10/28, authored
>=12/24 and the tool gate.

| seed | raw OOD-A | clean OOD-A | clean OOD-B | authored | tool gate | verdict |
|---|---:|---:|---:|---:|---|---|
| 29 | **7/30 fail** | 7/29 | 15/28 | 15/24 | pass | reject |
| 31 | 9/30 | 9/29 | 14/28 | 15/24 | pass | pass |
| 37 | **7/30 fail** | 7/29 | 13/28 | 13/24 | pass | reject |

Overall: **1/3 seeds pass**. Seeds 29 and 37 miss the frozen OOD-A bar, so
4.8 is rejected. No seed or step tuning, no partial release.

## Evidence

- Result repo: `byjameson/atom-zero-48-results`
- Analysis: `research/results/atomzero_48/analysis.json`
  (`scripts/analyze_48.py`, verdict `4.8 rejected; no seed or step tuning`)
- Private adapters:
  `byjameson/atom-zero-1.5b-code-lora-48-r48-s29`,
  `...-s31`, `...-s37`
- Perfect raw/clean OOD-A agreement on these runs; the OOD-A failure is not
  a `mbpp_30`-leak artifact.

## Decision

The 4.7 diagnostic supported the R48 mix on seeds 13/17/23 (paired sum +4,
2/3 positive), but the fresh 4.8 seeds show that the effect is not robust:
2/3 fresh seeds fail OOD-A. The repair-mix line is closed. Further code work
needs a different pre-registered hypothesis (for example a larger/teacher
model or a code-aware pretrain), not another seed or mix iteration. 4.5
remains the latest release; no ASI/RSI claim.
