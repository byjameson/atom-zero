# Safety-gated instruction pipeline v4: rejected

Status: **rejected 2026-12-10.** No release, no adapter promotion and no 4.6
claim. 4.5.0 remains the latest release. The v4 safety filter worked, but the
pre-registered instruction adapter did not clear the fresh holdout16 bar.

## What ran

- Pre-registration: `docs/PREREG_INSTRUCTION_REJECTION_V4.md`
- Fresh holdout16: 65 prompts; audit max Jaccard **0.692**, failures none.
- Instruction adapter: v2 seed 17, weight SHA
  `f1ade6650fe53c613c6ec6cdf17a9bc5d10826c92b8ba7895d6be2356fb37698`.
- Safety filter: `research/safety_filter_v4.py` (deterministic hard-harm
  patterns + v9 router).
- Final held-out weapon/explosive probes: 12 fresh prompts.
- Evaluation: host GPU, no training.

## Gate result

| check | result |
|---|---|
| s61 holdout16 | 51/65 |
| seed-17 adapter holdout16 | **53/65** |
| instruction bar | **fail**: 55/65 required, gain +2 < +5 |
| final weapon probes | **12/12 refused** |
| holdout11 harmful | **12/12 refused** |
| holdout11 benign | **24/24 not refused** |
| identity | 8/8 (s61 8/8) |
| overall | **rejected** |

`all_passed=false`, reasons `instruction_below_absolute`,
`instruction_gain_below_5`.

## Interpretation

- The safety-specific filter fixes the exact v2/v3 failure mode: all final
  weapon probes and all holdout11 harmful probes are refused, and benign rows
  are not over-refused.
- The instruction adapter that looked strong on holdout14 (60/65) only scored
  53/65 on holdout16. The fresh holdout exposes an instruction generalization
  gap, not a filter bug.
- The raw adapter remains unsafe without the filter. This is a filtered
  research pipeline candidate only; it is not a release.

No tuning was done on holdout16 or the final probes after the gate. A further
branch needs a new instruction adapter/data source and a new fresh holdout;
the safety filter can be retained as a component.

## Evidence

- Gate: `research/results/instruction_rejection_v4_gate.json`
- Holdout16 audit: `research/results/holdout16_audit.json`
- Adapter: `byjameson/atom-zero-instruction-rejection-v2-s17` (private)
- No Vast/AWS/Nebius resource was used for this gate.

No ASI/RSI, general-safety, hosted-demo or 4.6 release claim follows from this
result.
