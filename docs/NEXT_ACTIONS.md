# Next actions (2026-12-07 04:20 UTC)

## Status

- **6B pretrain complete**: `-vast-190600`, 13 parts / 3,439,751,748 bytes,
  sha `9dcdd178...`, internal step **190,600**, seen **5,973,606,400**,
  297,113,600 params, 173 tensors, **0 nonfinite**. The local join/load
  matched the manifest.
- **Gate 1 complete (protocol only)**: `two_model_eval_6b_step190600.json`
  is on HF; fresh pass **0/6**, MBPP pass **0/30**, valid 6/30, clean 6/29,
  patch 3/26, tool gate **pass** (`report_6b_eval.py` exit 0). This equals
  the raw-base baseline and is **not** a capability claim.
- Next: Gate 2 SFT + eval is running on Vast instance **64509291**
  (`vast/run_sft_6b.sh`); the 05:30 UTC automation
  `aut_24eb74ac40012pYKesU3mLLkqj` checks the uploads.
- No release/ASI claim yet.

## Post-run (free-first)

| UTC | Job | Automation |
|---|---|---|
| 05:30 | Gate 2 SFT result check; Gate 3 report if both JSONs exist | `aut_24eb74ac40012pYKesU3mLLkqj` |

- Kaggle kernels: `kaggle/final_eval_6b`, `kaggle/final_sft_6b` (private T4,
  dataset-mounted checkpoint). Both were still QUEUED after hours, so the
  Vast fallback was used; the free kernels remain available.
- Dataset prep: `scripts/prepare_kaggle_final.py` puts `model.pt` at the
  dataset root and verifies step=190,600 + finite state before upload; the
  kernels glob `**/model.pt`. The Kaggle CLI skips directories by default.
- Vast fallback scripts: `vast/run_eval_6b.sh`, `vast/run_sft_6b.sh`.
- Vast image fixes: uninstall broken torchvision (`a402eeb`), pin
  `peft==0.13.2` for torch 2.4 (`a50074f`), and reduce the tool adapter
  config to standard LoRA keys (`d1fa470`). With these, Gate 1 ran and
  uploaded its JSON.
- Gate 1 evidence: `research/results/two_model_eval_6b_final.json`
  (sha256 `30300519...`).
- Gate 3 must wait for the Gate 2 JSON; no release/ASI claim.

## Notes

- HF private storage is ~34GB after the cleanup; the Storage Box has the
  Modal 27.4k and 50k archives.
- `data/mbpp_code_sft` (732 train / 82 eval) is force-added to git; a fresh
  clone contains it. CPU and RTX 3050 CUDA 1-step SFT smokes passed.
- 87,000 / 68,800 / 65,600 checkpoints remain on HF; the final is
  `-vast-190600`.
