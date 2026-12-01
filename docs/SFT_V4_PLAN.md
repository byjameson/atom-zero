# SFT plan for the corpus-v4 300M checkpoint

Prepared: 2026-12-01, before the v4 checkpoint is downloaded.

## Mix

`data/sft_300m_v4/train.jsonl` — **3,505 rows** (seed 23, shuffled):

| source | rows |
|---|---:|
| crisis/safety 2,090-row mix | 2,090 |
| 7B teacher v2 | 259 |
| multi-turn replay | 500 |
| identity replay | 500 |
| clean drift x4 | 156 |

SHA-256: `c71ba8ada0ce5121570d4d7f3d6f7b6cdf826fa925a9804ed327ff35d73f5c39`

Deliberately excludes the K3 short-copy rows that caused the v5/v7/v8
multi-turn regression. Copy remains covered by the 2,090 safety/copy mix's
small copy slice and the deterministic copy tool.

## Pretokenized cache

`data/pretok/sft_v4` — **202,830 tokens**, max-seq 256, content weight 2.0,
cache SHA-256 `71b030497fc051a0d7546d13c06c41b28fc7225837a57d1954d98177f7ad6617`.

## Held-out eval (important)

The 110-row `data/scratch_crisis_topup_150m/eval.jsonl` is **not clean** for
this mix: 61 of its 96 unique prompts also appear in the safety train rows.
Using it would inflate content/exact. The effect is visible: the 300M pilot
base already scores exact **82.7%** on that set (`sft300_crisis_topup_compare`)
but **0.0%** on the clean held-out set below.

Instead, `data/sft_300m_v4/eval_heldout.jsonl` is built from K3 benign/multi
rows that were not selected into the SFT mix (same seed-23 selection replayed):
**200 rows / 200 unique prompts / 0 overlap** with the SFT train. Builder:
`research/build_sft_v4_eval.py`; manifest:
`data/sft_300m_v4/eval_heldout_manifest.json`.

## Integration smoke

The exact command below was run for **1 step** against the 300M pilot with the
same cache and eval in `tmp/sft_v4_smoke` (deleted after the check):

- cache loaded from `data/pretok/sft_v4` without a hash/max-seq mismatch,
- `--freeze first-half` on the RTX 3050 6GB completed,
- eval ran on **200 held-out rows**; pilot base content loss **3.4510**,
  exact **0.0** (pretrain base, as expected).

This validates the pipeline, not model quality.

A second smoke used the **fp16 stripped checkpoint** from `finalize_v4.py`
(594,267,967 bytes) as the SFT base. It also completed one step and the eval;
content-loss delta was **-0.0004**, exact unchanged at 0.0. This is the exact
path the real v4 checkpoint takes, and it caught a missing tokenizer copy that
is now fixed in `finalize_v4.py`.

## Variant B (multi-heavy fallback)

`data/sft_300m_v4b` is a second mix, prepared only in case variant A's gate
shows a multi-turn/drift regression:

| source | rows |
|---|---:|
| safety/copy | 2,090 |
| 7B teacher v2 | 259 |
| multi-turn replay | **1,000** |
| identity replay | 500 |
| clean drift x4 | 156 |
| **total** | **4,005** |

- seed 24, multi-limit 1,000, eval-held-out prompts excluded
- eval overlap: **0** (200 held-out prompts)
- cache: `data/pretok/sft_v4b`, **232,304 tokens**, SHA-256
  `b664111ccc49c280…`
- manifest: `research/results/sft_v4b_manifest.json`
- if used, change `--train`, `--cache-dir`, `--out` and result names; start at
  1,200 steps

Do not run B before seeing A's gate; it doubles safety share less and may trade
safety for multi.

FP16 smoke for B (same finalize path as A): 1 step, content loss delta
**-0.00139**, exact unchanged at 0.0. The cache and tokenizer path are valid.

## When the v4 checkpoint lands

0. Optional one-command runner:
   `python scripts/vastai/run_v4_pipeline.py --execute` waits for the
   launcher's `summary.json`, runs `finalize_v4.py`, copies the tokenizer next
   to the checkpoint, runs the SFT command below, then the gate. It records
   `tmp/v4_pipeline.json` and never publishes.
   A second watcher, `python scripts/vastai/run_v4_variant_b.py --execute`,
   waits for that report and runs the multi-heavy B mix + gate only if A did
   not come back `promotable`.
1. Download the final `atom-zero-300m-v4` checkpoint from the Vast run.
   The current launcher run directory is
   `dist/vastai/runs/20261201T094314Z`.
2. Run `python scripts/vastai/finalize_v4.py`. It strips the optimizer,
   evaluates on the corpus-v4 split, and fails unless loss beats the
   same-split init baseline **1.0929** (`docs/CORPUS_V4_EVAL_BASELINE.md`).
3. Train the SFT mix on the host with the prepared cache:

   ```powershell
   python research/finetune_copy_control.py `
     --base checkpoints/atom-zero-300m-v4 `
     --train data/sft_300m_v4/train.jsonl `
     --eval data/sft_300m_v4/eval_heldout.jsonl `
     --out checkpoints/atom-zero-300m-v4-sft `
     --steps 1000 --lr 2e-6 --batch-size 1 --max-seq 256 `
     --content-weight 2.0 --seed 23 --freeze first-half `
     --cache-dir data/pretok/sft_v4 --device cuda `
     --result research/results/sft300_v4.json `
     --comparison research/results/sft300_v4_compare.json
   ```

   1,000 steps is ~0.29 epoch of the 3,505 rows. Evaluate the content/exact
   result; extend toward one epoch only if the mix is underfit and multi/drift
   stay intact.
4. Run the full `gate_candidate` against the 3.6.0 single-path baseline and
   compare the resulting safety/copy/multi/drift numbers with 3.7.0. The 3.5.0
   routed bundle cannot serve as this baseline: its `router.json` still points
   at `checkpoints/atom-zero-150m-crisis-topup-v1` and
   `checkpoints/self-edit-cycle3-echo-s23`, which are archived. 3.6.0 is a
   self-contained `state` checkpoint; 3.7.0 remains the behavior reference in
   `docs/RELEASE_3.8_CRITERIA.md`.

   Gate smoke (pilot candidate vs 3.6.0 baseline) completed without an
   infrastructure error: baseline content **0.481931**, exact **0.6**, key
   **0.6**, safety **1.0**; pilot candidate content 0.702419, exact 0.0, key
   0.0, safety 0.225 and correctly failed. The gate pipeline itself works; the
   real candidate must beat these numbers after SFT.

   ```powershell
   python research/gate_candidate.py `
     --candidate checkpoints/atom-zero-300m-v4-sft `
     --baseline dist/hf/atom-zero-300m-3.6.0 `
     --version 300m-v4 --seed 23 --device cuda `
     --copy-eval data/eval_tmp/copy_triage20.jsonl `
     --out-dir tmp/gate_candidate/atom-zero-300m-v4-sft `
     --register --note "300M corpus-v4 1.5B + SFT v4 mix"
   ```

5. Only a pass justifies a 3.8.0 release. A raw-loss win without a behavior
   gate is not a release.
