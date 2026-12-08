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

> **Dense prompt bug (2026-12-08 09:00 UTC):** the 287M `DenseProposer`
> used a "Write a Python function..." prompt for the first patch, while the
> SFT data and the 82-row evaluator use the "Fix this Python file... File:
> buggy.py ... Test failure: none" format. The dense-pipeline OOD rows taken
> before this fix are **prompt-confounded** and are superseded. The prompt is
> now built in one place (`research/code_prompts.py`) and covered by
> `tests/test_harness_contracts.py` (11 tests). Corrected mix result: **1/30**
> (was 0/30); old/new/repair/soup are being re-run with the fixed prompt.
> The Qwen control used the chat-model prompt and remains a valid harness
> control, not a 287M comparison.

**Corrected harness control (2026-12-07 16:57 UTC):** Qwen2.5-Coder-1.5B
with `--policy pipeline` and pytest installed gives fresh **5/6**, MBPP
**8/30**, valid 30/30, clean 30/30, patch 30/30, tool gate pass. The harness
and task/protocol are valid at 1.5B scale. The missing pytest was the cause
of the earlier 0/30 pass counts. The 287M dense-pipeline re-tests are complete:
old **1/30**, 8k **1/30**, repair **0/30**, soup **2/30**; the corrected OOD
rows are in the table below.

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

| Model / run | In-dist 82 (512) | Repair 72 (512) | OOD MBPP 30 (corrected) | Tool gate |
|---|---|---|---|---|
| 6B base (Gate 1, 128) | - | - | **0/30 fixed** | pass |
| old MBPP SFT, seed 13 (512) | 7/82 (compile 74) | 7/72 (compile 60) | **1/30*** (`mbpp_17`) | pass |
| 8k CodeFeedback SFT, seed 13 | 5/82 (compile 77) | - | **1/30*** (`mbpp_17`) | pass |
| repair SFT, seed 13 | - | **13/72** (compile 66) | **0/30 fixed** | pass |
| model soup (old + 8k) | **8/82** (compile 80) | - | **2/30*** (`mbpp_17`, `mbpp_22`) | pass |
| oracle best-of-2 (old + 8k) | 10/82 | - | - | - |
| Qwen2.5-Coder-1.5B pipeline (control, not Atom Zero) | - | - | **8/30** | pass |
| distill SFT (774 teacher rows, 3k steps) | **6/82** (compile 81) | **6/72** (compile 61) | **0/30* -> 1/30 fixed** | mbpp clean 30/30 |
| mix distill (soup + 774 teacher + 732 MBPP) | **12/82** (compile 71) | **8/72** (compile 61) | **1/30 fixed** (mbpp_17) | mbpp clean 30/30 |
| 1.5B Atom Zero code LoRA, seed 13 (file-fix) | fresh 4/6 | - | **9/30** | pass |
| 1.5B Atom Zero code LoRA, seed 17 (file-fix) | fresh 4/6 | - | **11/30** | pass |
| 1.5B Atom Zero code LoRA, seed 23 (file-fix) | fresh 5/6 | - | **5/30** | pass |
| 1.5B zero-shot / old 600 / 2.5k LoRA | - | - | superseded (pre-fix) | - |

`*` measured with the pre-fix dense prompt; re-testing with the file-fix
prompt. The corrected 287M OOD rows use `--policy dense-pipeline` (scripted
read/patch/test, pytest installed); the Qwen control uses `--policy pipeline`.
The earlier `0/30` rows are invalid (missing pytest) and are not evidence.
Every corrected OOD run still has valid 30/30 and clean 30/30, patch 30/30;
the protocol is healthy, the task solving is weak.

## Verdict

- Corrected OOD with the file-fix prompt: base **0/30**, old **0/30**,
  new8k **0/30**, repair **0/30**, soup **0/30**, mix **1/30**. The 287M OOD
  ceiling is 0-1/30.
- The code-specialized Qwen2.5-Coder-1.5B control gets **8/30**, so the
  harness and task are solvable; the 287M gap is capacity/data, not a parser
  bug and not the missing-pytest artifact alone.
- The 774-row teacher-distill pilot **regressed** (82 6/82, repair 6/72,
  OOD 0/30) versus the soup (8/82, 2/30) and old SFT (7/82, 7/72). The
  Qwen-1.5B teacher rows are too few/stylistically narrow; the next attempts
  must mix them with the original corpus, scale the teacher (7B/30B, more
  samples), or move to a code-aware pretrain.
- The mix (soup + 774 teacher + 732 MBPP) reaches **12/82 in-distribution**
  (best 287M) but still **0/30 OOD**; the 287M ceiling is clear. The
  code-specialized Qwen-1.5B control is 8/30, so the next free-first branch
  is a 1.5B Atom Zero code LoRA (Kaggle T4) evaluated with the deterministic
  pipeline, not more 287M SFT.
- **1.5B Atom Zero code LoRA is the first replicated OOD gain**: seed 13
  **9/30**, seed 17 **11/30**, seed 23 **5/30**; fresh **4/6, 4/6, 5/6**;
  tool gate **pass** on all three. All three seeds exceed the 287M best
  (1/30); two exceed the Qwen control (8/30). The 2-of-3 rule is satisfied
  **3/3**. `release_6b_gate.py`: task-pass delta **+15**, tool gate pass.
- **Post-release OOD-B (MBPP 41-70)**: the 4.3.0 seed-13 adapter scores
  **10/30** on a split never used for training or recipe selection
  (`mbpp_43,44,51,52,53,58,62,64,65,66`), mbpp clean/patch **30/30**.
  Fresh six was skipped for this exploratory baseline; tool gate therefore
  reports false in that JSON. This strengthens, but does not replace, the
  pre-specified 11-40 evidence.
- **287M OOD-B**: base **0/30**, mix **1/30**, soup **0/30**, teacher distill
  **2/30**; the 287M ceiling holds on the second split too.
- **4.3.0 was released 2026-12-08** on PyPI, GitHub, HF, ModelScope, dev.to,
  X and LinkedIn. The released adapter is seed 13; seeds 17/23 are merge
  replications. No ASI/RSI claim.
- The repair model is the only paired held-out functional gain (7 -> 13 of 72)
  and it is in-distribution; it does not transfer to OOD.
- Next: a code-aware pretrain or a 7B teacher, not more 287M SFT.

## What would change the verdict

1. A larger, independently replicated OOD gain (more MBPP tasks or a second
   benchmark), not just the 30-task split.
2. A code-specialized/larger backend with the tool protocol still passing.
3. A documented agent-loop/repair gain on OOD tasks, not only the synthetic
   repair split.

The 4.3.0 claim is limited to the recorded 1.5B code-LoRA evidence; it is not
a 6B coding claim and not an ASI/RSI claim.
