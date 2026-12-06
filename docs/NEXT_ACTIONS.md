# Next actions (2026-12-06 21:05 UTC)

## Status

- **Vast 4090 is live**: instance `64364835`, `$0.4015/h`, balance `$11.77`.
- At 23:24 UTC the run was at **185,001 / 190,600** (5,790,138,368 tokens),
  **~58.6k tok/s**, GPU 100%, 70°C.
- Remaining ~5,600 steps ≈ 184M tokens → **~50 minutes**, **~$0.4 more**.
- Manual safety upload `-vast-185051` verified: 13 parts / 3,439,751,748
  bytes, sha `6a4fd12e...`. The scheduled uploader also started
  `-vast-185101`; the pruner keeps the latest three.
- Kaggle T4 eval path validated on the earlier 6B-base kernel: fresh 0/6,
  MBPP 0/30, valid 6/30, clean 5/28, patch 6/30, tool_gate **pass**. This is
  a mid-run protocol check, not the final checkpoint result.
- The first SFT smoke exposed a missing-data bug: `data/mbpp_code_sft` was
  gitignored. The 446KB rows are now committed (`1e82ce6`); a fresh clone
  contains them and a 1-step 63M CPU SFT from that clone passed (base 7.5330
  → control 7.2371, exact 0/82). A local RTX 3050 CUDA smoke also passed:
  device cuda, base 8.235844 → control 8.040035, exact 0/2, checkpoint
  278,746,975 bytes. The corrected T4 smoke stayed queued >45 minutes and was
  deleted with its private dataset to avoid blocking the 03:00 Gate 1 T4
  queue; the 06:00 final SFT is the real T4 attempt, with Vast fallback.
- A server-side watchdog uploads/verifies the final `-vast-190600` checkpoint
  and destroys the instance; a failed final upload stops the instance instead.
- 87,000 is safe: `byjameson/atom-zero-6b-v6-ms-87000`, 13 parts,
  3,439,752,147 bytes, sha `d9153144...`.
- No 6B-complete claim, no final SFT, no release, no ASI claim.

## Free-first post-run (Kaggle/Colab first, Vast fallback)

| UTC | Job | Automation |
|---|---|---|
| 01:30 | Private Kaggle dataset `gkhanava/atom-zero-6b-final-190600` from the final HF checkpoint | `aut_24d3117510011iMjhfPMlBUH4v` |
| 03:00 | Gate 1 dense eval on Kaggle T4; JSON upload; Vast fallback | `aut_24d3172490015OwjRUbp0WNcKo` |
| 06:00 | Gate 2 SFT + eval on Kaggle T4; upload; Vast fallback | `aut_24d317250001wStwRxhfO42Fto` |

- Kaggle kernels: `kaggle/final_eval_6b`, `kaggle/final_sft_6b` (private T4,
  dataset-mounted checkpoint). The earlier T4 controller kernel
  `gkhanava/atom-zero-two-model-eval-6b-base` is **COMPLETE**, so the Kaggle
  T4 eval path is validated; the final kernel only swaps in the final
  checkpoint dataset.
- Dataset prep: `scripts/prepare_kaggle_final.py`. The Kaggle CLI **skips
  directories** by default, so the script puts `model.pt` at the dataset root
  and the kernels glob `**/model.pt`. An end-to-end smoke with a synthetic
  step-190600 checkpoint passed: the private test dataset listed both
  `model.pt` and `chat_en_bpe8k.json`, then was deleted.
- Vast fallback scripts: `vast/run_eval_6b.sh`, `vast/run_sft_6b.sh`.
- Gate 2 must follow Gate 1; no release/ASI claim.

## Notes

- HF private storage is ~34GB after the cleanup; the Storage Box has the
  Modal 27.4k and 50k archives.
- The 63M SFT pipeline smoke passed (1 step; base 8.2358 → control 8.0400);
  `vast/run_sft_6b.sh` runs a 1-step smoke before the 2,000-step job.
- 68,800 and 87,000 both have HF checkpoints; 87,000 is the resume point.
