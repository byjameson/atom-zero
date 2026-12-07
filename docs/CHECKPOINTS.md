# Checkpoint inventory (2026-12-07 00:30 UTC)

HF is the source of truth. Provider volumes (Modal, ModelScope `/tmp`,
Kaggle sessions) are ephemeral.

## Safe on HF

| Repo | Step | Parts / bytes | SHA-256 |
|---|---|---|---|
| `byjameson/atom-zero-6b-v6-ms-vast-190600` | **190,600** | 13 / 3,439,751,748 | `9dcdd178830b838e60ede240c51ee3cd8964351967e09a28933c65531a06c54b` |
| `byjameson/atom-zero-6b-v6-ms-vast-sft-2000` | 2,000 SFT | 1 / 1,188,495,487 | `e408318cb19d1eab4eadf9e726d1772d603df44ad7279214d9814594820fd701` |
| `byjameson/atom-zero-6b-v6-ms-vast-185051` | 185,051 | 13 / 3,439,751,748 | `6a4fd12e7dbb60a0e016a7af4919b45eaf78aa3e85951fadfcb321f92106b5d4` |
| `byjameson/atom-zero-6b-v6-ms-vast-174551` | 174,551 | 13 / 3,439,751,748 | `a3a3a67bceccb6bad7ff14f3eb9ed585d73443a30cd8eb8006a5ec6e9d64e331` |
| `byjameson/atom-zero-6b-v6-ms-vast-163951` | 163,951 (internal 163,800) | 13 / 3,439,751,748 | `4556b9c24fb064652f7010aef054e8b711736055c704f9adec07426abef7df48` |
| `byjameson/atom-zero-6b-v6-ms-87000` | 87,000 | 13 / 3,439,752,147 | `d915314460cec58f20ff68f213ec71135371ac912543f8bea0fb86a4c6405cfd` |
| `byjameson/atom-zero-6b-v6-ms-68800` | 68,800 | 13 / 3,439,752,147 | `780c89d461667f295a2ddc165222343ce3c6e51989c3b3d4c28b5ca08aadfa5e` |
| `byjameson/atom-zero-6b-v6-ms-65600` | 65,600 | 13 / 3,439,752,147 | `cb2c1cd559c6b53283afb47097737b8b5739e498b2edfdbc492ca6fcadcde286` |

The clean repo is a rolling channel; overwritten parts remain reachable in
git history. Status/eval/SFT JSONs and the 1.5B tool adapters are also on HF.
The `-vast-<step>` repo name is the **log step at upload time**; the checkpoint
inside is the last local save (every 200 steps), so its internal step can be
up to 199 lower. The manifest sha/bytes are authoritative.

### Restore test (2026-12-06)

`-vast-163951` was downloaded, joined and loaded on the PC:

```text
bytes          3,439,751,748
sha256         4556b9c2... (matches manifest)
internal step  163,800
seen           5,095,424,000
config         vocab 8192, dim 1280, layers 14, heads 16, ff 5120
params         297,113,600
state tensors  173
finite         true
```

This verifies the sharded HF backups are restorable before the final gate.
The scheduled uploader also started `-vast-185101` while the manual
`-vast-185051` backup completed; the pruner will keep the latest three.

### Final checkpoint verification (2026-12-07 00:30 UTC)

`-vast-190600` was downloaded, joined and loaded on the PC:

```text
step           190,600 / 190,600
seen           5,973,606,400
total_steps    190,600
config         14 layers, dim 1280, 16 heads, ff 5120, seq 512
params         297,113,600
state tensors  173
nonfinite      0
bytes          3,439,751,748
sha256         9dcdd178... (matches manifest)
Vast instance  NO_INSTANCES (watchdog destroyed it)
```

This satisfies the final checkpoint precondition for Gate 1.

## Storage Box archive (2026-12-06)

- `/atomzero-archive/2026-12-06/hf-6b/atom-zero-6b-v6-modal-27351`:
  16 files, 3,439,755,736 bytes; SFTP size verification passed; the HF repo
  was deleted after the archive.
- `/atomzero-archive/2026-12-06/hf-6b/atom-zero-6b-v6-ms-50000`:
  16 files, 3,439,841,956 bytes; SFTP size verification passed; the HF repo
  was deleted after the archive. Both 2026-12-06 archives are now complete.

## Deleted during the HF cleanup (2026-12-06)

- Old 6B checkpoints: `-ms-snapshot` (30k), `-ms-31200`, `-ms-clean` (41.3k),
  `-ms-colab`, `-6b-v6-ckpt`, `-vast-87951`.
- Private 4.2.0 candidates: `-4.2.0-rc`, `-s17`, `-s23`, `-s29`. The public
  4.2.0 release (`byjameson/atom-zero-300m`) and the selected `v26` remain.
- This freed ~35GB and brought the private file total from ~90GB to ~34GB.
  The remaining Vast backups are pruned to the latest three.

## Completed Vast run (2026-12-07 00:30 UTC)

Instance `64364835` (RTX 4090, Ontario CA) resumed `-ms-87000` at 07:41 UTC
and reached **190,600 / 190,600** at ~00:15 UTC. The final
`-vast-190600` checkpoint is verified (13 parts, 3,439,751,748 bytes, sha
`9dcdd178...`, internal step 190,600, finite state). The watchdog destroyed
the instance; `vastai show instances` now returns **NO_INSTANCES**.
The uploader's periodic `-vast-<step>` snapshots are the safety net; the
final repo is the Gate 1 checkpoint.

## Only on ModelScope (upload pending)

- None for the main lineage. The final live checkpoint at step **87,000**
  (2,578,841,600 tokens) was uploaded to
  `byjameson/atom-zero-6b-v6-ms-87000` on 2026-12-06 03:19 UTC (13 parts,
  3,439,752,147 bytes, sha `d9153144...`). The trainer was stopped before the
  single-run cap; no newer checkpoint exists.

## Archived: Modal 27,351

The Modal account/volume is gone. The exact checkpoint was recovered on HF as
**`byjameson/atom-zero-6b-v6-modal-27351`** (13 parts, 3,439,751,748 bytes,
sha256 `23a6dbb4...a634b21c`; saved at step 27,400, last log 27,351), then
moved to the Storage Box:

`/atomzero-archive/2026-12-06/hf-6b/atom-zero-6b-v6-modal-27351` — 16 files,
3,439,755,736 bytes, size-verified. The HF copy was deleted afterwards, so do
not expect the HF repo to resolve.

No reconstruction is needed. The 27,200 -> 27,351 reconstruction kernel was
deleted.

## Policy

- Upload a checkpoint to HF before relying on a provider's volume.
- Never claim a checkpoint is available unless its HF parts + manifest exist.
- Recovery order: latest HF `-vast-*` backup -> `-ms-87000` -> `-ms-68800`
  -> `-ms-65600`; the older 50k/41.3k/31.2k/30k/27.4k lineage is in the
  Storage Box archive, not on HF.
