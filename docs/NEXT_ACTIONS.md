# Next actions (2026-12-06 13:40 UTC)

## Status

- **Vast 4090 is live**: instance `64364835`, host 259493 (Ontario, CA),
  `$0.4015/h`, balance `$14.95`.
- Resumed the verified **87,000** checkpoint at 07:41 UTC; by 13:36 UTC the
  run was at **123,701 / 3,781,459,968 tokens**, **~58.6k tok/s**, GPU 100%.
- Remaining 66,899 steps ≈ 2.19B tokens → **~10-11 hours**, **~$4 more**.
- Latest verified safety upload: `-vast-121701`, 13 parts / 3,439,751,748
  bytes, sha `e670c08f...`; next every 10,000 steps. Live log at
  `byjameson/atom-zero-6b-v6-ms-vast/train_log.jsonl`.
- The pruner kept the latest three (`100601`, `111151`, `121701`) and deleted
  `-vast-90051`.
- The in-instance pruner keeps the latest three `-vast-<step>` repos.
- HF private storage is back to ~34GB after the cleanup; the Storage Box has
  the Modal 27.4k archive and is finishing the 50k archive.
- A server-side watchdog runs inside the instance. It waits for the trainer,
  verifies the final `-vast-190600` checkpoint on HF (13 parts + manifest),
  then **destroys** the instance; if the final upload is missing it **stops**
  the instance (disk preserved, GPU billing stops). The local PC can be shut
  down; the 3-hour local monitor is optional and only runs when the PC is on.
- 87,000 is safe: `byjameson/atom-zero-6b-v6-ms-87000`, 13 parts,
  3,439,752,147 bytes, sha `d9153144...`.
- No 6B-complete claim, no final SFT, no release, no ASI claim.

## Immediate: monitor the Vast run

1. Every 2-3 h: `vastai show instances` + SSH to the instance and check
   `tail -n 6 /workspace/train_vast.log`; the step must advance and tok/s stay
   in the 45-60k range.
2. Confirm the periodic backup appears on HF around step 97,000, then every
   10,000 steps; verify 13 parts, byte total, and manifest sha.
3. If loss is NaN/Inf, throughput collapses, or the instance stops: upload the
   newest local checkpoint, then destroy the instance.
4. When step 190,600 is reached: verify the final `-vast-190600` checkpoint,
   download/join-test one copy, then **destroy instance 64364835**.
5. Do not start the ModelScope A10 again; the Vast run is the main trajectory.

## After 6B

1. Dense eval on the final base (fresh + MBPP, real
   `HF_ENDPOINT=https://huggingface.co`); report fresh/MBPP/valid/clean/patch
   and the tool gate. Protocol-only until tasks actually pass.
2. Final SFT, then the release gates and the 0.1 release; no ASI/RSI claim
   until demonstrated.
3. Update `docs/CHECKPOINTS.md`, model cards, HF/PyPI/GitHub/ModelScope and the
   dev.to article for the release.

## Notes

- The Modal 27,351 is **safe on HF** in
  `byjameson/atom-zero-6b-v6-modal-27351` (13 parts, 3,439,751,748 bytes,
  sha `23a6dbb4...`). No reconstruction is needed.
- 68,800 and 87,000 both have HF checkpoints; 87,000 is the resume point.
- The 87,000 checkpoint was restore-tested on Vast: joined 13 parts,
  3,439,752,147 bytes, sha `d9153144...` exactly.
