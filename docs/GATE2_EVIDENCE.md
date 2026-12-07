# Gate 2 evidence (2026-12-07)

This file consolidates the coding-capability evidence for the final 6B
checkpoint, the SFT/repair/soup variants and the 1.5B bridge tier. It is an
evidence table, not a release approval.

## Protocol

- Controller: tool policy = `byjameson/atom-zero-1.5b` + tool adapter;
  code backend = the listed checkpoint.
- Fresh six tasks + MBPP; `--max-new` is stated per row.
- OOD MBPP is the excluded MBPP 11-40 split (never in the SFT corpus).
- In-distribution MBPP is the held-out 82 rows from `data/mbpp_code_sft`.
- Repair set is 72 held-out MBPP tasks mutated into compiling-but-wrong
  variants with real test failures.
- Functional pass counts come from the VMware Ubuntu sandbox running the real
  MBPP assertions (`research/run_mbpp_tests.py`).

## Results

| Model / run | In-dist 82 (512) | Repair 72 (512) | OOD MBPP 30 (512) | Tool gate |
|---|---|---|---|---|
| 6B base (Gate 1, 128) | - | - | 0/30 | pass |
| old MBPP SFT, seed 13 (128) | - | - | 0/30 | pass |
| old MBPP SFT, seed 13 (512) | 7/82 (compile 74) | 7/72 (compile 60) | 0/30 | pass |
| 8k CodeFeedback SFT, seed 13 | 5/82 (compile 77) | - | 0/30 | pass |
| repair SFT, seed 13 | - | **13/72** (compile 66) | 0/30 | pass |
| model soup (old + 8k) | **8/82** (compile 80) | - | not run | - |
| oracle best-of-2 (old + 8k) | 10/82 | - | - | - |
| 1.5B zero-shot code backend | - | - | 0/30 | pass |
| 1.5B code LoRA, 600 steps | - | - | 0/30 | pass |
| 1.5B code LoRA, 2.5k steps | - | - | 0/30 | pass |

Every OOD run has valid 30/30 and clean 29-30/30, patch 28; the protocol is
healthy, the task solving is not.

## Verdict

- `release_6b_gate.py`: task-pass delta **0**, `coding_capability_claim:
  NOT SUPPORTED`; 2-of-3 seed rule unmet.
- **No 4.3.0 release; no ASI/RSI claim.**
- The repair model is the only paired held-out functional gain (7 -> 13 of 72)
  and it is in-distribution; the soup is the best single 287M in-distribution
  result (8/82). Neither transfers to the OOD MBPP 11-40 split.
- The 1.5B zero-shot and both code LoRAs (600 and 2.5k steps) also fail OOD, so
  the current evidence points at capacity/data-distribution rather than a
  single SFT bug. The 2.5k run trained 2 epochs (3.9M tokens) and still got
  0/30; it is not an under-training artifact.

## What would change the verdict

1. A non-zero OOD MBPP 11-40 pass that repeats on 2-of-3 seeds (same protocol).
2. A code-specialized/larger backend that solves OOD tasks, with the tool
   protocol still passing.
3. A documented repair/agent-loop gain on OOD tasks, not only on the synthetic
   repair split.

Until one of these is recorded, 4.2.0 remains the public release.
