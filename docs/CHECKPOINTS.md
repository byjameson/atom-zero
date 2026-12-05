# Checkpoint inventory (2026-12-05 08:20 UTC)

HF is the source of truth. Provider volumes (Modal, ModelScope `/tmp`,
Kaggle sessions) are ephemeral.

## Safe on HF

| Repo | Step | Parts / bytes | SHA-256 |
|---|---|---|---|
| `byjameson/atom-zero-6b-v6-ms-50000` | 50,000 | 13 / 3,439,752,147 | `9af3c0562d282d4d7328f439085301de6c0e5bab0bcc6694754ce73a6f307cdf` |
| `byjameson/atom-zero-6b-v6-ms-clean` | ~41,300 | 13 / 3,439,752,147 | `31074df2a66c39267df1626c90efa7b11a759f00c3aae09568dd2f7f1f20afdd` |
| `byjameson/atom-zero-6b-v6-ms-31200` | 31,200 | 13 / 3,439,752,147 | (manifest in repo) |
| `byjameson/atom-zero-6b-v6-ms-snapshot` | 30,000 | 13 / 3,439,752,147 | (manifest in repo) |

The clean repo is a rolling channel; overwritten parts remain reachable in
git history. Status/eval/SFT JSONs and the 1.5B tool adapters are also on HF.

## Only on ModelScope (upload pending)

- None for the main lineage. The live 50,000 checkpoint was uploaded to
  `byjameson/atom-zero-6b-v6-ms-50000` on 2026-12-05 10:40 UTC (13 parts,
  3,439,752,147 bytes, sha `9af3c056...`). Training continues from it.

## Lost

- **Modal 27,351 validation checkpoint**: the HF repo
  `byjameson/atom-zero-6b-v6-ms-modal-27351` returns 404 and there is no
  `modal`/`27351` file in the status repo. The Modal account was closed, so
  the volume data is gone.
- This does not block training continuity: 30k, 31.2k and 41.3k are newer and
  safe. It is lost for audit, exact reproduction and any seed-diversity claim.
- A **reconstruction** is possible from the 27,200 snapshot in HF git history
  (revision `27ea5af15`, sha `d48a2da6...`) with
  `vast/reconstruct_27351.sh`; it is not bit-identical and must be labelled
  "reconstructed".
- Modal app code (`modal/atom_zero_train.py`) and scripts are in git, safe.

## Policy

- Upload a checkpoint to HF before relying on a provider's volume.
- Never claim a checkpoint is available unless its HF parts + manifest exist.
- Recovery order: latest HF snapshot (41.3k) -> 31.2k -> 30k.
