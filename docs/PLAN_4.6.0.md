# Atom Zero 4.6.0 plan — code LoRA v3

Status: **pre-registered before training.** This is a code-expert candidate,
not a general capability or ASI/RSI claim.

## Hypothesis

The 4.4.0 code LoRA v2 used 20,432 CodeFeedback/MBPP rows plus 1,417 verified
mutation-repair rows. A v3 trained on the same 20,432 rows plus **1,885**
verified repair rows should improve the 24-task authored repair holdout without
losing the frozen OOD gate.

The repair rows are built by mutating canonical MBPP train solutions, running
the real tests, and keeping only compiling variants that fail. No OOD task
(11-40, 41-70, 71-100) is used for training.

## Data

- `data/code_sft_v2_20k/train.jsonl`: 20,432 rows (19,700 CodeFeedback Python +
  732 MBPP file-fix).
- `data/repair_sft_v3/train.jsonl`: 1,885 verified repair rows (5 mutation
  candidates per MBPP task; real test failures).
- Combined and shuffled with seed 137: **22,317 rows**.

## Training

- Base: `byjameson/atom-zero-1.5b`
- LoRA rank 32, alpha 64, 1,200 steps, seq 512, batch 1, grad-accum 8,
  lr 1e-4, seed 13/17/23
- Platform: Kaggle GPU (T4 x2) was the first choice. The v2 kernel produced
  0 B of output after 80+ minutes, so the run fell back to the pre-agreed
  order. AWS `eu-north-1` returned `InsufficientInstanceCapacity` for
  `g6.xlarge`, `g6.2xlarge`, `g5.xlarge`, `g4dn.xlarge` and
  `g4dn.2xlarge` in every AZ, and the SCP denies other regions. The run
  therefore uses three Vast.ai RTX 4090 instances, one pre-registered seed
  each, with the identical data and training arguments below.
- Data for the GPU job: private Hub dataset
  `byjameson/atom-zero-code-sft-v3-22k` (`train.jsonl`, 22,317 rows),
  checksum-verified by row count on each instance.
- Outputs: one PEFT adapter per seed, then OOD-A (fresh + tool gate),
  clean OOD-B, and the authored 24-task holdout per seed.

### Run log (2026-12-10 UTC)

- Seeds 17 and 23 completed the 1,200-step training on the first Vast
  attempt, but the evaluator expected `adapter_config.json` at the run
  directory while the trainer writes it under `$OUT/adapter`. The eval
  failed after training, the instances uploaded their logs and were
  destroyed. Their adapters were not used.
- Both seeds were relaunched with the identical data and arguments after
  the runner was fixed to evaluate `$OUT/adapter` and to upload the adapter
  before any eval runs. No seed, step or hyperparameter was changed.
- Seed 13 completed 1,200 steps in its first run; its final adapter is
  preserved at `byjameson/atom-zero-1.5b-code-lora-v3-s13` and its gate
  eval is running.

## Gate

All three seeds must pass before any release:

1. clean OOD-B (MBPP 41-70 minus audited leaks 49/67) **>= 10/28**;
2. OOD-A (MBPP 11-40) **>= 9/30** (4.3.0 baseline);
3. 24-task authored code holdout **>= 12/24** for every seed;
4. tool gate pass.

If a seed misses any gate, 4.6 is rejected; no seed or step tuning. If all
three pass, the published adapter is the seed with the best authored holdout,
with the other seeds reported. No partial release.

## Decision (2026-12-10)

**4.6 is rejected.** Seed 13 scored **OOD-A 7/30**, below the frozen 9/30
bar. The same run scored clean OOD-B **12/28** (bar 10/28) and fresh **5/6**.
The pre-registered rule is explicit: one seed missing one gate rejects the
release, with no seed or step tuning.

The evaluator's first attempt lost the JSONs after the authored-eval import
error, but the OOD-A/B task lines and the adapter were preserved; the
counts above come from that log. An eval-only rerun of seed 13 and the
already-running seeds 17/23 are being completed for the internal record
only. They cannot reopen 4.6 under this pre-registration.

### Seed results (2026-12-10)

| seed | OOD-A 11-40 | clean OOD-B 41-70 | fresh 6 | tool gate | authored 24 |
|---|---:|---:|---:|---|---:|
| 13 | **7/30 fail** | 12/28 | 6/6 | pass | pending |
| 17 | 9/30 | 13/28 | 5/6 | pass | pending |
| 23 | 13/30 | 13/28 | 4/6 | pass | pending |

Seeds 17 and 23 individually clear the two MBPP bars and the tool gate, but
seed 13 misses OOD-A. Under the frozen rule the candidate is rejected
regardless of the remaining seeds. The authored rerun uses the 24-task
holdout without the `--split` filter, which had incorrectly selected zero
tasks on the first attempt; the measurement is being repeated for the record.
A second authored issue was fixed: the evaluator now sets the chat template
from the base model, because the adapter folder does not carry
`chat_template.jinja`.

## Claim policy

A pass is a narrow code-repair result on held-out MBPP slices and 24 authored
tasks. It is not a general coding, chat, safety, continual-learning or ASI/RSI
claim. 4.5 remains identity-only.
