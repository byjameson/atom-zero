# Next actions (2026-12-07 00:30 UTC)

## Status

- **6B pretrain complete**: `-vast-190600`, 13 parts / 3,439,751,748 bytes,
  sha `9dcdd178...`, internal step **190,600**, seen **5,973,606,400**,
  297,113,600 params, 173 tensors, **0 nonfinite**. The local join/load
  matched the manifest.
- The Vast watchdog destroyed the 4090 instance; `vastai show instances`
  returns **NO_INSTANCES**.
- The private Kaggle dataset `gkhanava/atom-zero-6b-final-190600` is being
  created now from the final checkpoint (the 01:30 prep automation was
  removed because this step is already running).
- Next: Gate 1 dense eval, then Gate 2 SFT; Vast only as fallback.
- No release/SFT/ASI claim yet.

## Post-run (free-first)

| UTC | Job | Automation |
|---|---|---|
| 03:00 | Gate 1 dense eval on Kaggle T4; JSON upload; Vast fallback | `aut_24d3172490015OwjRUbp0WNcKo` |
| 06:00 | Gate 2 SFT + eval on Kaggle T4; upload; Vast fallback | `aut_24d317250001wStwRxhfO42Fto` |

- Kaggle kernels: `kaggle/final_eval_6b`, `kaggle/final_sft_6b` (private T4,
  dataset-mounted checkpoint). The earlier T4 controller kernel
  `gkhanava/atom-zero-two-model-eval-6b-base` is **COMPLETE**, so the T4 eval
  path is validated.
- Dataset prep: `scripts/prepare_kaggle_final.py` puts `model.pt` at the
  dataset root and verifies step=190,600 + finite state before upload; the
  kernels glob `**/model.pt`. The Kaggle CLI skips directories by default.
- Vast fallback scripts: `vast/run_eval_6b.sh`, `vast/run_sft_6b.sh`.
- Vast Gate 1 had two image issues: broken torchvision
  (`torchvision::nms`) and `peft==0.22.0` requiring `torch.distributed.tensor`
  on torch 2.4. The scripts now uninstall torchvision (`a402eeb`) and pin
  `peft==0.13.2` (`a50074f`). Gate 1 is running on instance **64499777**;
  the 03:30 UTC automation checks the JSON.
- Gate 2 must follow Gate 1; no release/ASI claim.

## Notes

- HF private storage is ~34GB after the cleanup; the Storage Box has the
  Modal 27.4k and 50k archives.
- `data/mbpp_code_sft` (732 train / 82 eval) is force-added to git; a fresh
  clone contains it. CPU and RTX 3050 CUDA 1-step SFT smokes passed.
- 87,000 / 68,800 / 65,600 checkpoints remain on HF; the final is
  `-vast-190600`.
