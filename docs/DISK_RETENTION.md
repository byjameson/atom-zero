# Disk retention

Rule: **delete what is reproducible; archive what is not; keep the current
release and its gate baseline.**

## Keep locally

- `checkpoints/atom-zero-300m-routed-v24` — current 4.1.0 bundle.
- `checkpoints/atom-zero-300m-hardzero-sft` — 4.1 echo path.
- `checkpoints/atom-zero-300m-v4copy3-sft` — current content/copy path.
- `checkpoints/atom-zero-300m-3.7-general` — base path.
- `checkpoints/atom-zero-300m-copy-3.7` — echo training base.
- `checkpoints/atom-zero-300m-routed-v22` + `echoov3s-sft` — 4.0 source for
  comparison.
- `checkpoints/atom-zero-150m-routed-3.5.0` — released 150M tier.
- `dist/hf/atom-zero-300m-4.1.0` — current staged release.
- `dist/hf/atom-zero-300m-3.6.0` — product/gate baseline.
- `dist/hf/atom-zero-150m-3.5.0` — 150M release.
- current training/eval data (`data/agent_code_sft`,
  `data/mbpp_sft`, `data/multi_turn_v3`, gates).

## Archived elsewhere (safe to delete locally)

- **Storage Box** `atomzero-archive/2026-12-02/models`: v4 raw, v4bc, v4copy3,
  v4id, v7, crisis — 6/6 size + SHA-256 verified.
- **Hugging Face**: released 3.6.0/3.7.0/3.8.0/3.9.0/4.0.0/4.1.0 bundles and
  model cards.
- **GitHub/PyPI**: release tags and package artifacts.

## Deleted 2026-12-02

- Duplicate state copies: `3.7-copy`, `3.7-copy-state`, `3.7-general-state`
  (hashes matched `copy-3.7`).
- Archived old SFT weights: `v4bc-sft`, `v4id-sft`.
- Old echo/crisis branches: `echoov2-sft`, `echoov3-sft`, `crisismt-sft`.
- Old 3.9 candidate `routed-v15` (3.9.0 is on HF; 3.9 echo `echoov3s` kept
  through v22).
- `dist/vastai` raw v4 run (archived to Storage Box).
- `dist/hf` 3.7.0, 3.8.0, 3.9.0, 4.0.0 (all on HF; 4.1.0 and 3.6.0 kept).
- Empty `routed-cycle*` checkpoint directories.

## Rule for future runs

- Before deleting a checkpoint, check `research/registry/candidates.jsonl` and
  the release notes for its metrics.
- If it is a released or promotable model, confirm it is on HF and/or Storage
  Box first.
- Never delete `dist/hf/atom-zero-300m-3.6.0` (gate baseline) or the current
  release stage.
- Keep `data/scratch_corpus_v6` until the v6 pretrain decision; it is the
  corpus, not a generated checkpoint.
