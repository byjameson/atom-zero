# Checkpoint inventory (2026-12-05 08:20 UTC)

HF is the source of truth. Provider volumes (Modal, ModelScope `/tmp`,
Kaggle sessions) are ephemeral.

## Safe on HF

| Repo | Step | Parts / bytes | SHA-256 |
|---|---|---|---|
| `byjameson/atom-zero-6b-v6-ms-68800` | 68,800 | 13 / 3,439,752,147 | `780c89d461667f295a2ddc165222343ce3c6e51989c3b3d4c28b5ca08aadfa5e` |
| `byjameson/atom-zero-6b-v6-ms-65600` | 65,600 | 13 / 3,439,752,147 | `cb2c1cd559c6b53283afb47097737b8b5739e498b2edfdbc492ca6fcadcde286` |
| `byjameson/atom-zero-6b-v6-ms-50000` | 50,000 | 13 / 3,439,752,147 | `9af3c0562d282d4d7328f439085301de6c0e5bab0bcc6694754ce73a6f307cdf` |
| `byjameson/atom-zero-6b-v6-ms-clean` | ~41,300 | 13 / 3,439,752,147 | `31074df2a66c39267df1626c90efa7b11a759f00c3aae09568dd2f7f1f20afdd` |
| `byjameson/atom-zero-6b-v6-ms-31200` | 31,200 | 13 / 3,439,752,147 | (manifest in repo) |
| `byjameson/atom-zero-6b-v6-ms-snapshot` | 30,000 | 13 / 3,439,752,147 | (manifest in repo) |
| `byjameson/atom-zero-6b-v6-modal-27351` | 27,400 (last log 27,351) | 13 / 3,439,751,748 | `23a6dbb42a9523651ad79d52825982c09b18136ab56fbcb17f416290a634b21c` |

The clean repo is a rolling channel; overwritten parts remain reachable in
git history. Status/eval/SFT JSONs and the 1.5B tool adapters are also on HF.

## Only on ModelScope (upload pending)

- None for the main lineage. The live 50,000 checkpoint was uploaded to
  `byjameson/atom-zero-6b-v6-ms-50000` on 2026-12-05 10:40 UTC (13 parts,
  3,439,752,147 bytes, sha `9af3c056...`). Training continues from it.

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
