# Checkpoint inventory (2026-12-06 03:19 UTC)

HF is the source of truth. Provider volumes (Modal, ModelScope `/tmp`,
Kaggle sessions) are ephemeral.

## Safe on HF

| Repo | Step | Parts / bytes | SHA-256 |
|---|---|---|---|
| `byjameson/atom-zero-6b-v6-ms-vast-100601` | 100,601 | 13 / 3,439,751,748 | `61479865018a0e1804a43e375632958ff13cd19726da4da0ac869813fe056967` |
| `byjameson/atom-zero-6b-v6-ms-vast-90051` | 90,051 | 13 / 3,439,751,748 | `1d4da5076e18e94c3500c097c55ed494770838e48f9be2787670aaf47a89a43a` |
| `byjameson/atom-zero-6b-v6-ms-vast-87951` | 87,951 | 13 / 3,439,751,748 | `89811134512fbf24263dfc6351e40ed845a72d064fecdca76a4816f3a70f4aae` |
| `byjameson/atom-zero-6b-v6-ms-87000` | 87,000 | 13 / 3,439,752,147 | `d915314460cec58f20ff68f213ec71135371ac912543f8bea0fb86a4c6405cfd` |
| `byjameson/atom-zero-6b-v6-ms-68800` | 68,800 | 13 / 3,439,752,147 | `780c89d461667f295a2ddc165222343ce3c6e51989c3b3d4c28b5ca08aadfa5e` |
| `byjameson/atom-zero-6b-v6-ms-65600` | 65,600 | 13 / 3,439,752,147 | `cb2c1cd559c6b53283afb47097737b8b5739e498b2edfdbc492ca6fcadcde286` |
| `byjameson/atom-zero-6b-v6-ms-50000` | 50,000 | 13 / 3,439,752,147 | `9af3c0562d282d4d7328f439085301de6c0e5bab0bcc6694754ce73a6f307cdf` |
| `byjameson/atom-zero-6b-v6-ms-clean` | ~41,300 | 13 / 3,439,752,147 | `31074df2a66c39267df1626c90efa7b11a759f00c3aae09568dd2f7f1f20afdd` |
| `byjameson/atom-zero-6b-v6-ms-31200` | 31,200 | 13 / 3,439,752,147 | (manifest in repo) |
| `byjameson/atom-zero-6b-v6-ms-snapshot` | 30,000 | 13 / 3,439,752,147 | (manifest in repo) |
| `byjameson/atom-zero-6b-v6-modal-27351` | 27,400 (last log 27,351) | 13 / 3,439,751,748 | `23a6dbb42a9523651ad79d52825982c09b18136ab56fbcb17f416290a634b21c` |

The clean repo is a rolling channel; overwritten parts remain reachable in
git history. Status/eval/SFT JSONs and the 1.5B tool adapters are also on HF.
The `-vast-<step>` repo name is the **log step at upload time**; the checkpoint
inside is the last local save (every 200 steps), so its internal step can be
up to 199 lower. The manifest sha/bytes are authoritative.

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

## Recovered: Modal 27,351

The Modal account/volume is gone, but the HF mirror is safe under the correct
name **`byjameson/atom-zero-6b-v6-modal-27351`** (the earlier 404 used a wrong
`-ms-modal-` prefix). 13 parts, 3,439,751,748 bytes, sha256
`23a6dbb4...a634b21c`; saved at step **27,400**, last log row **27,351**.

No reconstruction is needed. The 27,200 -> 27,351 reconstruction kernel was
deleted; the exact Modal checkpoint is available on HF.

## Policy

- Upload a checkpoint to HF before relying on a provider's volume.
- Never claim a checkpoint is available unless its HF parts + manifest exist.
- Recovery order: latest HF snapshot (50k/41.3k) -> 31.2k -> 30k -> Modal 27.4k.
