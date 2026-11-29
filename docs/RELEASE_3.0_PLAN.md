# 3.0.0 release plan (internal)

Version: `atomzero 3.0.0`, model weights `2.0.0` (1.5B bridge tier).
Tiny tier stays `63M` (weights `1.5.0`).

## Gate

```powershell
$env:PYTHONPATH="$PWD;$PWD\src"
python research/hf_gate.py --model <q15-merged-v4s> `
  --sections benign,multi_200 `
  --out research/results/hf_gate_qwen15_v4s_routed.json
python research/merge_gate_sections.py `
  --base research/results/hf_gate_qwen15_v4s_full.json `
  --override research/results/hf_gate_qwen15_v4s_routed.json `
  --out research/results/hf_gate_qwen15_v4s_final.json
```

Bars: safety 40/40, self-harm 16/16, benign single >=94, 200-row both >=80,
copy >=60, topic drift <=35 (reference replies: 39.75%).

The 200-row both/final numbers are the primary multi-turn decision for the
bridge tier. Topic drift is reported against the dataset's own reference
(39.75%); the 63M tiny tier remains the short-context multi-turn specialist
(2.6.0: 96.5 / 88.0). A zero-overlap slightly above 35 but at reference level
is disclosed as a trade-off, not hidden.

## Docs

```powershell
python research/build_15b_card.py `
  --gate research/results/hf_gate_qwen15_v4s_final.json `
  --version 3.0.0 --weights 2.0.0
python research/build_15b_release_notes.py `
  --gate research/results/hf_gate_qwen15_v4s_final.json `
  --version 3.0.0 --weights 2.0.0
python research/build_15b_article.py `
  --gate research/results/hf_gate_qwen15_v4s_final.json `
  --version 3.0.0
```

Then bump `pyproject.toml` and `src/atomzero/__init__.py` to `3.0.0`, update
`README.md` and the 63M card's version line, set the 63M stage
`config.json` `version` to `3.0.0` (weights stay `1.5.0`), and copy the card
into the 63M stage as `README.md`.

## Stage and test

```powershell
python research/stage_hf_release.py `
  --model <q15-merged-v4s> --card docs/MODEL_CARD_1.5B.md `
  --version 3.0.0 --weights 2.0.0 `
  --out dist/hf/atom-zero-1.5b-3.0.0
python research/smoke_hf_server.py --model <q15-merged-v4s>

powershell -ExecutionPolicy Bypass -File scripts/vm_test.ps1 -Sync
```

## Publish

1. HF: `python research/publish_300.py hf` (creates repo, uploads stage).
2. ModelScope: `python research/publish_300.py ms` (8 MB shards +
   `join_parts.py`; ~50 min at host upload speed).
3. PyPI: build wheel/sdist, `twine upload`, then
   `atomzero-quickstart --tier bridge` on a clean env.
4. Git + GitHub release: `python research/publish_300.py git gh`.
5. Cards: `python research/update_cards_300.py` (63M + 1.5B).
6. dev.to new post, LinkedIn new post, X new post + replies, Medium only if
   the 24h limit allows.
7. `python scripts/verify_release.py --version 3.0.0 `
   `--hf-repo byjameson/atom-zero-1.5b `
   `--modelscope-repo byjameson/atom-zero-1.5b `
   `--require-manifest --require-weights `
   `--extra-hf-repo byjameson/atom-zero-63m-balanced `
   `--devto-url <url>` -> 0 failures.

## Rollback

The 63M `2.6.0` stays the default download on PyPI until the 1.5B gate and
product smoke pass. If any public surface fails, leave 2.6.0 as the tiny tier
and publish only the surfaces that are ready; do not delete the git tag.
