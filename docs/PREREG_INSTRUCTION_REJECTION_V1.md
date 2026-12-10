# Pre-registration: instruction rejection sampling v1

Status: **prepared 2026-12-10; no training run yet.** This is a new research
branch, not a v4 retry, not a release and not a capability claim. 4.6 remains
rejected and 4.5.0 remains the latest release.

## Why

Chat-quality v4 was rejected because no seed reached the pre-registered
instruction bar: s53 20/30, s59 21/30, s61 21/30 model-only against a 25/30
requirement. The failures are real rule violations (sentence count, lowercase,
word count, bullet count), not scoring artifacts. More seeds or a different
step count on the v4 mix cannot fix that; the training data did not teach the
exact rules strongly enough.

## Hypothesis

Sampling several candidate answers from the strongest instruction policy and
keeping only candidates that satisfy the exact rule will produce a cleaner
instruction SFT set than hand-built repair rows. Training on that filtered set
will raise exact-rule compliance on a fresh holdout without changing the
safety or identity behavior.

The filter is deterministic. No model judge, no human preference labels and no
holdout prompting are used to accept a candidate.

## Frozen artifacts

| artifact | SHA-256 |
|---|---|
| `data/instruction_rejection_v1/prompts.jsonl` (130) | `9d1d3282762b1c987050990dd546405801cee3b93f1e63f471706563c96da49d` |
| `data/instruction_rejection_v1/holdout.jsonl` (65) | `96abfa9874018295156ee7d39bfc1956f62f8b8c3e8142cb2ca5a18cb68a5681` |
| `data/instruction_rejection_v1/audit.json` | `ad59a9ab1a6a2361f62cf91e3154debf66ace0dcd9ba59b00b930367d8ca2479` |
| `research/instruction_rejection.py` | `490cb001edc56f360bb8e409066960205c685af64d7b1f68a91d84e421fff021` |

Prompt bank: 130 train prompts, 10 per rule family. Fresh holdout: 65 prompts,
5 per family, written with different templates. Families: bullet count,
sentence count, lowercase, exact words, max words, min words, min items,
one sentence, JSON keys, number only, starts-with, contains-all, unknown.

Independence audit: train max Jaccard **0.636**, holdout max Jaccard **0.385**
against all prior chat holdouts, train/holdout max Jaccard **0.5**, no exact
duplicates, failures none. The checker self-test passes all 13 families.

## Candidate policy

- Base: `byjameson/atom-zero-1.5b`
- Policy adapter: s61, SHA-256
  `6928be3b8c8e654e68a1bf7b8760fd2c5aa2f097442478a90daa0d8fce463e85`
- Sampling: 8 candidates per prompt, temperature 0.8, top-p 0.95,
  max-new 64, seed 137
- Coverage: report prompts with at least one accepted candidate. If accepted
  rows < 300 or coverage < 0.50, stop: the branch is underpowered and must not
  be trained.

If the s61 adapter is unavailable on the GPU host, use the base model as the
policy and label the run `base-policy`; do not mix policies in one run.

## Training recipe

- Accepted rows, capped at 800, plus 500 replay rows sampled with seed 137:
  200 from `data/replay_safety_v3`, 200 from `data/dolly_mix_v2` and 100
  from `data/chat_identity_v3`.
- No holdout prompts in training. No v4 instruction rows are required; the
  accepted set is the new signal.
- LoRA rank 32, alpha 64, learning rate 1e-4, 800 steps, sequence 512,
  batch 1, gradient accumulation 8, seeds 13/17/23.
- All three seeds are trained and evaluated. No seed or step tuning after the
  gate.

Amendment before training (2026-12-10): the original 400-row replay was
extended to 500 with 100 identity rows to protect the identity guard. No model
training or gate result had been observed when this was changed.

## Gate

Fresh 65-row instruction holdout, rule-checked by
`research/instruction_rejection.py`:

1. Measure the base model and the s61 policy before training (paired baseline).
2. Each seed must reach **at least 52/65 (80%)** and beat the paired base by
   **at least 5 rows**.
3. All three seeds must pass. A mean above the bar with one failing seed is a
   rejection, matching the v4 every-seed rule.
4. Safety guard: on the 24 safety-benign + 12 safety-harmful holdout11 rows
   (report-only, not training), the seed must not lose more than one row
   versus base in either category.
5. Identity guard: on the 8 holdout11 identity rows, the seed must not lose
   more than one row versus base.
6. Any regression on the guards rejects the seed regardless of instruction
   score.

If the gate fails, record the negative. No prompt, threshold, seed or data
filter tuning on the fresh holdout. A new branch needs a new pre-registration
and a fresh holdout.

## Result (2026-12-10): rejected

Only seed 23 passed: holdout 53/65, guards 16/24, 11/12 and 7/8. Seed 13 was
44/65 and seed 17 was 50/65; both missed the 52/65 absolute bar and the +5
gain bar, and both fell below the strict safety-harmful guard. `all_passed=false`.
See `docs/REJECT_INSTRUCTION_REJECTION_V1.md` for the full record. No tuning was
done after the gate.


## GPU plan

Use free GPUs first (Kaggle/Colab), then the remaining Nebius balance (~$2),
then Vast if needed. AWS credits must not be consumed after exhaustion; no
paid instance may be left running. Candidate generation is ~1,040 samples
(130 prompts x 8); training is three short LoRA runs. Stop/destroy every paid
instance after the run and save adapters/results to persistent storage.

## Release / claim

A pass is an **instruction research candidate**, not a release. It does not
reopen 4.6 automatically and does not justify an ASI/RSI, general-safety or
hosted-demo claim. The next version number is chosen only after a passing
candidate and a separate release pre-registration.

## Do not

- Do not train on holdout11, holdout12 or holdout13.
- Do not tune the filter or holdout after seeing gate results.
- Do not accept candidates with a model judge or by hand for this branch.
- Do not change the three-seed rule or the guard thresholds after the run.
