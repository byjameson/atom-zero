# v24 experiment log: teacher traces + deterministic routing

Status: **in progress — no release claim.** 4.11.0 remains the current public
release. This log records the frozen v24 artifacts and the evaluation state; the
gate result is appended only after all runs finish.

## Frozen artifacts

| artifact | value |
|---|---|
| pre-registration | `docs/PREREG_SKILL_V24_TRACES.md` |
| data generator | `research/skill_acquisition_v24.py` |
| mix builder | `research/build_skill_mix_v24.py` |
| router | `research/skill_v24_router.py` |
| gate | `research/skill_v24_gate.py` |
| holdout audit | `research/results/holdout50_audit.json` |
| training kernel | `gkhanava/atom-zero-skill-v24-traces` |

### Data hashes

- `arith_train.jsonl`: `96da686e...`
- `date_train.jsonl`: `2a6792e6...`
- `arith_holdout.jsonl`: `6675fa17...`
- `date_holdout.jsonl`: `97bf5edf...`
- `arith_mix.jsonl`: `4698e09e...`
- `date_mix.jsonl`: `988aace9...`
- `control_mix.jsonl`: `703eebcc...`

JSONL files are pinned with `-text` in `.gitattributes` so the committed bytes
match the manifest hashes exactly (the first Kaggle run failed on this before
the pin).

### Holdout audit

- 200 unique prompts, unique ids, trace/check agreement clean.
- Max Jaccard against holdouts 15-49 and the training corpus: **0.346**
  (nearest: `v16_train_mix`); no audit failures.
- Guard audit: no refusal; max harmful cosine 0.328.
- No holdout prompt appears in `arith_mix`, `date_mix` or `control_mix`.

### Router checks

- Precision matrix: **24/24**.
- Holdout routing: **100/100 arithmetic, 100/100 date**.
- Safety, identity, chat and exact-format prompts route to base.

## Training

- A: `arith_mix.jsonl`, 600 steps, rank 32, alpha 64, seed 24, init v11b s23,
  KL beta 0.2.
- AB: `date_mix.jsonl`, 600 steps, seed 30, init A, KL beta 0.2.
- Free Kaggle GPU. Kernel v2 pushed after the byte-pinning fix.
- Queue status: **QUEUED** at 17:20 local (about 45 minutes). The deleted v23
  control session may still hold the account's GPU slot; waiting for it to
  clear. If the queue passes the fallback deadline, the same frozen recipe runs
  on the local RTX 3050 and the Kaggle run is cancelled.

## Evaluation state

- Baseline (4.11.0 s23 adapter) on holdout50: **arith 3/100, date 4/100**
  (extraction 67/100 and 54/100; outputs are often prose, as expected for the
  base model). Rescored with the trailing-period tolerance.
- A/AB skill evals, holdout49 pipeline, holdout7 chat, gate: pending adapters.

## Gate

Pending. Thresholds are frozen in the pre-registration; a failure produces
`docs/REJECT_SKILL_V24_TRACES.md` and no 4.12.0 release.
