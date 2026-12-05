# Checkpoint inventory (2026-12-05 08:20 UTC)

HF is the source of truth. Provider volumes (Modal, ModelScope `/tmp`,
Kaggle sessions) are ephemeral.

## Safe on HF

| Repo | Step | Parts / bytes | SHA-256 |
|---|---|---|---|
| `byjameson/atom-zero-6b-v6-ms-clean` | ~41,300 | 13 / 3,439,752,147 | `31074df2a66c39267df1626c90efa7b11a759f00c3aae09568dd2f7f1f20afdd` |
| `byjameson/atom-zero-6b-v6-ms-31200` | 31,200 | 13 / 3,439,752,147 | (manifest in repo) |
| `byjameson/atom-zero-6b-v6-ms-snapshot` | 30,000 | 13 / 3,439,752,147 | (manifest in repo) |

The clean repo is a rolling channel; overwritten parts remain reachable in
git history. Status/eval/SFT JSONs and the 1.5B tool adapters are also on HF.

## Only on ModelScope (upload pending)

- Live checkpoint **step 50,001 / 1,366,458,368 tokens** at
  `/mnt/workspace/ckpt/model.pt` on the persistent ModelScope volume.
- Not yet on HF. The instance is currently stopped/not starting.
- First action when it starts: upload this checkpoint to HF, then run the
  cap eval. If the volume is lost, resume from the clean 41.3k snapshot.

## Lost

- **Modal 27,351 validation checkpoint**: the HF repo
  `byjameson/atom-zero-6b-v6-ms-modal-27351` returns 404 and there is no
  `modal`/`27351` file in the status repo. The Modal account was closed, so
  the volume data is gone.
- This does not block training continuity: 30k, 31.2k and 41.3k are newer and
  safe. It is lost for audit, exact reproduction and any seed-diversity claim.
- Modal app code (`modal/atom_zero_train.py`) and scripts are in git, safe.

## Policy

- Upload a checkpoint to HF before relying on a provider's volume.
- Never claim a checkpoint is available unless its HF parts + manifest exist.
- Recovery order: latest HF snapshot (41.3k) -> 31.2k -> 30k.
