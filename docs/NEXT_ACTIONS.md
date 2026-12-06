# Next actions (2026-12-06 03:25 UTC)

## Status

- The A10 hit the **8 h single-run cap** at 03:28 UTC. The trainer was stopped
  cleanly at step **87,000** (`seen` 2,578,841,600 tokens).
- Final checkpoint is safe on HF:
  `byjameson/atom-zero-6b-v6-ms-87000`, 13 parts, 3,439,752,147 bytes,
  sha256 `d915314460cec58f20ff68f213ec71135371ac912543f8bea0fb86a4c6405cfd`.
- The account showed **~3 h of free quota left**; the current run ended only
  because of the single-run cap.
- No eval at 87,000 yet; no completed 6B, no SFT, no release, no ASI claim.

## Immediate: start a fresh A10 session (free quota)

1. On ModelScope `My Notebook`, click **Start** on the GPU row. If a captcha
   appears, STOP and let the user solve it; never solve a captcha.
2. When Running, open `View` -> terminal; `cd /mnt/workspace/atom-zero &&
   git pull --rebase`.
3. Verify the persistent checkpoint is still step **87,000**:
   `python -c "import torch; d=torch.load('/mnt/workspace/ckpt/model.pt',map_location='cpu',weights_only=False); print(d.get('step'), d.get('seen'))"`.
4. Run the dense eval with the real HF endpoint:
   `HF_ENDPOINT=https://huggingface.co EVAL_OUT_NAME=two_model_eval_6b_step87000.json bash colab/ms_eval_6b.sh`
   and verify the JSON (fresh/MBPP/valid/clean/patch/tool_gate). Protocol only;
   zero task successes is the expected result so far.
5. Restart training: `bash colab/ms_restart_6b.sh`; verify
   `--causal-sdpa --grad-accum 2 --total-steps 190600` and a 32,768-token/step
   heartbeat at ~20k tok/s.
6. Near the end of the quota, upload the newest live checkpoint before the
   instance stops. Do not restart after the final upload.

## After the free quota is fully exhausted -> Vast

1. Top up Vast by ~$15-20 (the remaining credit is not enough for the
   remaining ~3.4B tokens).
2. Pick a 24GB GPU (4090/3090) with `inet_down >= 500 Mbps`,
   reliability >= 0.98 and `dph_total <= $0.50/h`; test the HF download speed
   and destroy/switch if it is slow.
3. Resume from the newest HF checkpoint with `vast/run_6b.sh`; checkpoints
   upload to `byjameson/atom-zero-6b-v6-ms-vast`.
4. Destroy the Vast instance after the upload; verify the HF manifest and
   sha256, then update `docs/CHECKPOINTS.md`.

## Notes

- The Modal 27,351 is **safe on HF** in
  `byjameson/atom-zero-6b-v6-modal-27351` (13 parts, 3,439,751,748 bytes,
  sha `23a6dbb4...`). No reconstruction is needed.
- 68,800 and 87,000 both have HF checkpoints; the 87,000 branch is the newest.
- The stale 02:30/03:00 upload automations already fired; delete them.
