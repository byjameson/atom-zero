# Artifact storage

Date: 2026-12-01

## New primary storage

Hetzner Storage Box:

- host: `u734861.your-storagebox.de`
- user: `u734861`
- password: in `C:\Users\biris\Desktop\storage box.txt` (never commit)
- protocol: **SFTP/SCP only**; remote shell `exec` is disabled
- layout: `/atomzero-archive/<date>/...`

The 2026-11-30 archive was moved here:

| path | files | bytes |
|---|---:|---:|
| `/atomzero-archive/2026-11-30/checkpoints` | 35 | 5,623,214,631 |
| `/atomzero-archive/2026-11-30/dist` | 9 | 1,872,394,694 |
| **total** | **44** | **7,487,893,361** |

Moved contents:

- `checkpoints/`: self-edit cycle2/cycle3 echo, seed13/17/23, v3-proposed,
  echo-avg-34-c3, pilot-320
- `dist/`: atom-zero-150m-3.3.0 and 3.4.0 stage copies

Verification: server file count **44** and byte sum **7,487,893,361** matched
the Storage Box recursive listing exactly. After the match the old
`/root/atomzero-archive/2026-11-30` was deleted from `root@116.203.85.37`;
the server now has no `atomzero-archive` directory and **121 GB free**.

## 2026-12-01 lineage migration

Ten local paths were archived to `/atomzero-archive/2026-12-01/lineage`:

- `checkpoints/`: routed-3.4.0, cycle4b-v3replay, cycle4-e6, cycle4-e2,
  cycle3-echo-s23, 150m-crisis-topup-v1, 300m-v7, 300m-crisis-topup-v4
- `data/`: scratch_corpus_v3, scratch_corpus_v2

| check | value |
|---|---:|
| local files uploaded | **80** |
| local bytes | **9,047,638,566** |
| remote recursive files | **80** |
| remote recursive bytes | **9,047,638,566** |
| local paths after delete | **0 remaining** |
| local free after delete | **75.9 GB** |

The archive tool verifies every remote file size before deleting anything; an
independent SFTP recursive listing after the run matched the upload report
exactly. `ARCHIVE_LINEAGE=0`.

## 2026-12-06 HF private-storage cleanup

Hugging Face warned that private storage reached **90% of 100GB**. The Vast
run adds a 3.4GB checkpoint every 10,000 steps, so action was required.

Deleted as superseded/redundant (~35GB):

- 6B: `-ms-snapshot` (30k), `-ms-31200`, `-ms-clean` (41.3k), `-ms-colab`,
  `-6b-v6-ckpt`, `-vast-87951`.
- 4.2.0 private candidates: `-4.2.0-rc`, `-s17`, `-s23`, `-s29`.
- Kept: `-ms-65600`, `-ms-68800`, `-ms-87000`, `-vast-90051`,
  `-vast-100601`, public 4.2.0 and the selected `v26`.

Private file total after cleanup: **~34.4GB**. The Vast uploader now creates
one `-vast-<step>` repo per 10k steps, and an in-instance pruner keeps only
the latest three.

Archived to the Storage Box:

- `/atomzero-archive/2026-12-06/hf-6b/atom-zero-6b-v6-modal-27351`:
  16 files, 3,439,755,736 bytes; verified; HF copy deleted.
- `/atomzero-archive/2026-12-06/hf-6b/atom-zero-6b-v6-ms-50000`:
  16 files, 3,439,841,956 bytes; verified; HF copy deleted.

The archive script now strips surrounding quotes from the password line in
`Desktop/storage box.txt`; the file stores the password with quotes.

## Active tokenizer

The lineage archive removed `checkpoints/atom-zero-150m-crisis-topup-v1`, which
several scripts used as their default tokenizer path. The tokenizer is an
**active dependency**, not an archive-only artifact:

- canonical copy: `data/chat_en_bpe8k.json`
- bytes: **551,291**
- SHA-256: `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`
- legacy path restored for old scripts:
  `checkpoints/atom-zero-150m-crisis-topup-v1/chat_en_bpe8k.json`

`finalize_v4.py`, `run_v4_pipeline.py`, `make_corpus_v5.py`,
`topup_corpus_v5.py` and `build_common_eval.py` now default to the canonical
`data/` path. Do not archive or delete it without updating those defaults.

## Routed-bundle caveat

The released `checkpoints/atom-zero-150m-routed-3.5.0` and
`checkpoints/atom-zero-300m-routed-v9` directories contain `router.json` files
that reference external base/echo paths. After the lineage archive, those paths
no longer exist, so these directories are not self-contained for
`checkpoint_gate`.

Use `dist/hf/atom-zero-300m-3.6.0` (single `state` checkpoint) as the
gate baseline. The self-contained 3.7.0 product artifact is
`dist/hf/atom-zero-300m-3.7.0`; its `config.json` describes the bundle and it
does not depend on the archived router paths.

## Access from Windows

Use `sftp`/`scp` with the desktop credentials file. The Storage Box does not
provide a shell, so `rsync` is not available; use `scp -r` or `sftp put -r`.
For scripted access, `paramiko` over SFTP works.

## Policy

- Local disk holds only the active working set: current release checkpoint,
  active corpus build, current pretrain init, and code.
- Superseded releases, old checkpoints, and old corpora go to
  `/atomzero-archive/<date>/...` on the Storage Box, never to the PC forever.
- Test caches and reproducible smoke artifacts are deleted without archiving.
- Delete a local copy only after remote file count and byte sizes match.
- `research/archive_to_storage.py` performs the upload, verification and
  optional local delete over SFTP.

## Server

`root@116.203.85.37` is CPU-only personal storage. Do not write new archives
there now that the Storage Box is primary. Never delete user files there.
