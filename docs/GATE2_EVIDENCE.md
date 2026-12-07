# Gate 2 evidence (2026-12-07)

> **Protocol correction (2026-12-07 16:50 UTC):** the OOD 0/30 rows below were
> produced with the **two-model controller** (`--policy two`). A direct probe
> showed that its tool policy (`byjameson/atom-zero-1.5b` + tool adapter) can
> finish without calling `apply_patch`/`run_tests`, so the code backend is not
> always invoked. Those OOD rows are **protocol-confounded** and are being
> re-tested with the deterministic `--policy pipeline` (scripted
> read/patch/test). The in-distribution 82 and repair 72 rows used the direct
> code-model evaluator (`eval_code_sft_fixed.py`), not the two-model
> controller, and are not affected by this confound. Do not use the OOD 0/30
> rows alone for a capacity conclusion until the pipeline re-test is recorded.
>
> **Root cause found (2026-12-07 16:55 UTC):** every GPU eval script installed
> transformers/peft/datasets but **not pytest**. The controller's test command
> `python -m pytest test_buggy.py -q` therefore failed on every task with
> `No module named pytest`. The OOD **pass counts (0/30) are invalid**; the
> protocol checks (valid/clean/patch) still passed because they do not run
> pytest. After `pip install pytest`, a pipeline workspace with the correct
> Qwen `freq_element` gives `1 passed`. The in-distribution 82 and repair 72
> functional numbers came from the VM runner, which executes the assertions
> directly without pytest, so they are unaffected. All OOD evals are being
> re-run with pytest; do not use the old OOD 0/30 rows.

**Corrected harness control (2026-12-07 16:57 UTC):** Qwen2.5-Coder-1.5B
with `--policy pipeline` and pytest installed gives fresh **5/6**, MBPP
**8/30**, valid 30/30, clean 30/30, patch 30/30, tool gate pass. The harness
and task/protocol are valid at 1.5B scale. The missing pytest was the cause
of the earlier 0/30 pass counts. The 287M checkpoints are being re-tested with
`--policy dense-pipeline`; the old MBPP-only SFT is **1/30** so far
(`mbpp_17`), so the corrected number is non-zero. New8k, repair and soup are
still running; the corrected OOD rows are the next evidence.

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
