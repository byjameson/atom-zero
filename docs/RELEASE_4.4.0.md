# Atom Zero 4.4.0 - 1.5B Code LoRA v2

Status: **release candidate, not released.** The final 3/3 seed gate is
pending seed 23. No partial release.

## Summary

4.4.0 is the second code-LoRA iteration on the 1.5B bridge model. It uses a
larger corpus (21,849 rows), rank 32 and 1,200 steps. On the clean OOD-B
split (MBPP 41-70 minus the audited leaked tasks 49/67):

| seed | OOD-A 11-40 | OOD-B clean | fresh 6 | tool gate |
|---|---:|---:|---:|---|
| 13 | **11/30** | **13/28** | 5/6 | pass |
| 17 | 6/30 | **18/28** | 4/6 | pass |
| 23 | pending | pending | pending | pending |

4.3.0 baseline on the same splits: OOD-A 9/30, OOD-B clean 10/28, fresh 4/6.
Seed 13 is the selected candidate; seed 17 replicates OOD-B but regresses
OOD-A. Both finished seeds pass the 10/28 clean bar.

## What changed

- Code SFT corpus: 20k CodeFeedback + MBPP + repair (21,849 rows).
- LoRA rank 32 (up from 16), 1,200 steps (up from 600).
- OOD contamination audit; exact leaked MBPP solutions 30 / 49 / 67 found in
  CodeFeedback. The gate now excludes OOD-B tasks 49/67 and reports clean
  28-task scores.
- Release policy: all three seeds must pass; no 2/2 or 2/3 release.

## Artifacts

- Base: `byjameson/atom-zero-1.5b`
- Adapter (private until release): `byjameson/atom-zero-1.5b-code-lora-v2-s13`
- Evidence: `docs/OOD_B.md`, `docs/OOD_CONTAMINATION.md`,
  `research/results/pipeline_15b_lora_v2_s13_*`, `_s17_*`
- Previous release: 4.3.0 on PyPI/GitHub/HF/ModelScope

## Install and use

The library release is `atomzero==4.4.0` once the gate passes. The model is
used through transformers + PEFT; see `docs/MODEL_CARD_4.4.0.md`.

## Limitations

- 13-18/28 clean OOD-B; small, benchmark-specific.
- OOD-A regression on seed 17; seed 13 is selected because it improves both.
- 1.5B capacity, 512-token generation.
- No ASI/RSI claim.

## Release checklist

- [x] seed 13 clean gate pass
- [x] seed 17 clean gate pass
- [ ] seed 23 clean gate pass
- [ ] final `release_440_gate.py` 3/3
- [ ] version bump, model cards, PyPI, GitHub, HF, ModelScope, dev.to/social
