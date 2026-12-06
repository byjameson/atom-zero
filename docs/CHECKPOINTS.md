# Checkpoint inventory (2026-12-06 13:40 UTC)

HF is the source of truth. Provider volumes (Modal, ModelScope `/tmp`,
Kaggle sessions) are ephemeral.

## Safe on HF

| Repo | Step | Parts / bytes | SHA-256 |
|---|---|---|---|
| `byjameson/atom-zero-6b-v6-ms-vast-121701` | 121,701 | 13 / 3,439,751,748 | `e670c08f136826369f96b7b706e0ecef353138790dae4c6bafeb15dfc7334f26` |
| `byjameson/atom-zero-6b-v6-ms-vast-111151` | 111,151 | 13 / 3,439,751,748 | `49ac59083eeb514768563e32750b8a42bad925626a66ef51eb82612dd5fd0a78` |
| `byjameson/atom-zero-6b-v6-ms-vast-100601` | 100,601 | 13 / 3,439,751,748 | `61479865018a0e1804a43e375632958ff13cd19726da4da0ac869813fe056967` |
| `byjameson/atom-zero-6b-v6-ms-87000` | 87,000 | 13 / 3,439,752,147 | `d915314460cec58f20ff68f213ec71135371ac912543f8bea0fb86a4c6405cfd` |
| `byjameson/atom-zero-6b-v6-ms-68800` | 68,800 | 13 / 3,439,752,147 | `780c89d461667f295a2ddc165222343ce3c6e51989c3b3d4c28b5ca08aadfa5e` |
| `byjameson/atom-zero-6b-v6-ms-65600` | 65,600 | 13 / 3,439,752,147 | `cb2c1cd559c6b53283afb47097737b8b5739e498b2edfdbc492ca6fcadcde286` |

The clean repo is a rolling channel; overwritten parts remain reachable in
git history. Status/eval/SFT JSONs and the 1.5B tool adapters are also on HF.
The `-vast-<step>` repo name is the **log step at upload time**; the checkpoint
inside is the last local save (every 200 steps), so its internal step can be
up to 199 lower. The manifest sha/bytes are authoritative.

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

## Live Vast run (2026-12-06 07:50 UTC)

Instance `64364835` (RTX 4090, Ontario CA) resumed `-ms-87000` at 07:41 UTC
and runs at 52-58k tok/s. A separate uploader snapshots a unique
`byjameson/atom-zero-6b-v6-ms-vast-<step>` repo every 10,000 steps (first at
97,000); the live log goes to `byjameson/atom-zero-6b-v6-ms-vast`. Verify
each new repo's 13 parts and manifest sha before trusting it. Destroy the
instance after the final `-vast-190600` upload.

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
