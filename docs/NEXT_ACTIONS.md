# Next actions (2026-12-05 13:10 UTC)

## Pending: when the entire ModelScope quota ends -> Vast

1. Top up Vast by ~$15-20 (the remaining credit is not enough for the
   full run).
2. Pick a 24GB GPU (4090/3090) with `inet_down >= 500 Mbps`,
   reliability >= 0.98 and `dph_total <= $0.50/h`.
3. Resume the main 6B run from the newest HF `-ms-<step>` checkpoint with
   `vast/run_6b.sh`; checkpoints upload to
   `byjameson/atom-zero-6b-v6-ms-vast`.
4. **Do not forget the Modal reconstruction**: in the same Vast session run
   `vast/reconstruct_27351.sh` (about 2-3 minutes after the checkpoint and
   corpus are already local). It rebuilds ~27,351 from the 27,200 snapshot at
   HF revision `27ea5af15` (sha `d48a2da6...`) and uploads
   `byjameson/atom-zero-6b-v6-ms-27351-reconstructed`. Label it
   **reconstructed**; it is not bit-identical to the lost Modal checkpoint.
5. Destroy the Vast instance after the upload; verify the HF manifest and
   sha256, then update `docs/CHECKPOINTS.md`.

## Until then

- The A10 continues through sessions until the full quota is exhausted.
- `aut_245e44ab7001n7x4OyeHSiPZlH` runs at 18:35 UTC: upload the live
  checkpoint, tagged eval with `HF_ENDPOINT=https://huggingface.co`, restart
  and verify 32,768 tokens/step.
- The 50k checkpoint is safe in `-ms-50000`
  (sha `9af3c056...`); the step-50k protocol gate passed.
