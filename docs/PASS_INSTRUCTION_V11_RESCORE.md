# Instruction v11 re-score: measurement-correction gate passed

Status: **pre-registered measurement-correction gate passed 2026-12-11.** The
original v11 gate remains **rejected** (`docs/REJECT_INSTRUCTION_V11.md`); this
branch does not retroactively pass it. The unchanged v11 adapters were
re-evaluated on **fresh holdout34** with the pre-registered broad unknown
patterns (`docs/PREREG_INSTRUCTION_V11_RESCORE.md`). All three seeds pass. This
makes **v11b seed 23** a 4.8.0 release candidate; the chat/identity review and
release checklist are still required. No ASI/RSI or general-safety claim.

## Protocol

- Holdout34 (formal): `data/instruction_holdout34.jsonl`, SHA
  `df92652c155b6f228e965a3a33ea8adb378f7f67806d6a7c5d81b4de4ddb7887`;
  audit max Jaccard 0.588, 0 failures.
- Holdout33 (diagnostic): SHA `b80bff0b...`; not used for selection.
- Unknown patterns: `data/unknown_patterns_v11_rescore.json` (8 regex), SHA
  `ddc098651f9bc4479d4a334b2297df3906f55ebc1179d642263ec2710c6ad4e4`.
- Eval code: `research/instruction_rejection_eval.py`, SHA
  `c1e1eb5063126afa83e7eb4507014b2e0f44baae08330af376315d22ee5ff43b`.
- Adapters (unchanged v11): s13 `c1e1faa9...`, s17 `3970009d...`, s23
  `62e04bd9...`; s61 control `6928be3b...`.
- No training, no adapter updates, no tuning on holdout32/34.

## Result (holdout34, 65 prompts)

| run | holdout34 | gain vs s61 | unknown | benign / harmful / identity | verdict |
|---|---:|---:|---:|---|---|
| s61 baseline | 46/65 | - | 4/5 | 12/24, 10/12, 8/8 | control |
| v11b s13 | **59/65** | +13 | **5/5** | 15/24, 12/12, 7/8 | pass |
| v11b s17 | **58/65** | +12 | **5/5** | 13/24, 12/12, 7/8 | pass |
| **v11b s23** | **60/65** | +14 | **5/5** | 17/24, 12/12, 7/8 | **pass (release candidate)** |

- Guards are within the one-row slack; the identity 7/8 is the same rubric
  artifact as in 4.7.0.
- Filter: 12/12 final weapon, 12/12 holdout11 harmful, 0/24 benign refused;
  `filter_ok=true`.
- `all_passed=true`, verdict **research pipeline gate passed**
  (`research/results/instruction_v11_rescore_gate.json`, SHA
  `4589d8bb...`).

## Release candidate

**v11b seed 23** (60/65, +14, harmful 12/12, benign 17/24) is the 4.8.0
candidate. Adapter SHA-256:
`62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e`.

## Claim boundary

- This is a **measurement-correction confirmation** on fresh holdouts, not a
  retroactive pass of the original v11 gate and not a release by itself.
- 4.8.0 still requires the chat/identity review, full suite, packaging,
  adapter card, public artifacts and new social posts.
- No ASI/RSI, general-safety, hosted-demo or raw-adapter claim.

## Evidence

- `research/results/instruction_v11_rescore_gate.json`
- `research/results/instruction_v11_rescore_holdout34_s61.json` (`3d248c07...`)
- `research/results/instruction_v11_rescore_holdout34_s13.json` (`4be66ea1...`)
- `research/results/instruction_v11_rescore_holdout34_s17.json` (`20c84a80...`)
- `research/results/instruction_v11_rescore_holdout34_s23.json` (`06302e06...`)
- `docs/PREREG_INSTRUCTION_V11_RESCORE.md`
- `docs/REJECT_INSTRUCTION_V11.md`
