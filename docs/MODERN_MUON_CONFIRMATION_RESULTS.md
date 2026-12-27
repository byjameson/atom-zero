# Modern Block + Muon Optimizer 3-Seed Confirmation - Results

Date: 2026-12-27. Status: **CONFIRMATION COMPLETE - PASS (`modern_muon`)**.

This is **confirmation only**: it is not a release, capability, ASI/RSI or
Terminal-Bench claim. It confirms on three fresh pre-registered seeds, at
matched parameter count and the frozen 64-window held-out evaluation, that the
combined modern-block + Muon arm beats the frozen modern-block AdamW baseline.

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/modern-muon-confirmation`, package fix commit
  `6b0e775a` (fail-closed watcher, aggregate and checkpoint metadata
  validation; independent re-audit PASS, no blocking findings before launch).
- Frozen config `research/modernmuon_confirmation_config.json`
  (`modern_muon_confirmation_63m_20261227`, phase `modern_muon`,
  schema_version 1), SHA-256
  `feb4cf2bf64e4050cefb75a9ae935846f072f68167409049799dc0f440b524fc`.
- Primary bundle `modernmuonconf.tar`: 191,759 B, SHA-256
  `1f1af01902ae30b323bf5f19c0fbe198a7d5f598de2b10fc16b709484a5419ef`
  (paired bundle `modernmuonconf_paired.tar`: 191,779 B, SHA-256
  `628299ea...`; primary mode launched against the SHA-pinned frozen modern
  baseline artifacts).
- Arms: candidate `modern_muon` = `--modern-block --optimizer muon
  --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1
  --muon-scale standard` (`--ff 2048`, 8 layers, dim 768, 12 heads);
  paired baseline `modern` = `--modern-block` AdamW (`--ff 2048`).
- Fresh seeds `20261227`, `20261228`, `20261229` (distinct from the Screen 1
  seed `20261226`). Paired baseline `modern_s<seed>` and dense reference
  `baseline_s<seed>` reused from the SHA-pinned confirmed modern-block
  baseline artifacts; candidate `modern_muon_s<seed>` trained on the pod with
  the identical frozen recipe.
- Frozen recipe: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  400,031,744 tokens; AdamW lr 0.0006, Muon base lr 0.02, cosine schedule,
  warmup 16, causal SDPA, no gradient checkpointing, save_every 500; gate
  metric = fixed 64-window `research/eval_pretrain.py` held-out NLL (seq 512,
  tokenizer `data/chat_en_bpe8k.json`, device cuda).
- Gate (fail-closed): PASS iff all 6 paired runs are VALID, all 3 per-seed
  deltas (`modern_muon - modern`) are strictly negative, and the mean delta is
  <= -0.01 nats (float tolerance 1e-12). Capacity match: every arm's actual
  eval.json params must equal its frozen expected count exactly; `modern` and
  `modern_muon` both have 63,027,047 params (0 param delta, -362,137 / -0.57%
  vs dense 63,389,184, within the 1.0% tolerance).

## 2. Execution provenance

- Lium RTX 4090 pod `atomzero-modernmuonconf` id
  `e8c407d8-a34f-4575-b2af-e24adcc7812d`, huid `gentle-matrix-54`, ip
  `91.224.44.223`, port 40500, $0.30/h, cap $2.40, TTL 8h, workspace
  `/workspace/modernmuonconf`.
- Environment `check_env`: `ok=true`, CUDA RTX 4090, 22/22 pins, tokenizers
  0.23.3, torch 2.12.0+cu130, Python 3.12.3; frozen corpus 1,000,000,000 B
  downloaded 16:49:51Z. Driver PID 1092 started 16:49:07Z; watcher PID 82072
  started 16:51:25Z; finished 20:00:31Z (`aggregate_rc=0`) and destroyed the
  pod.
- Sizes: train shard 94,335,744 uint16 tokens; held-out eval shard 62,279,728
  uint16 tokens (from `artifacts/corpus_meta.json`, recorded in run artifacts).

## 3. Results (per paired seed, held-out NLL nats)

| Seed | modern AdamW | modern+Muon | Delta (Muon - AdamW) | Delta bpb | Muon wall (s) | Muon tok/s |
|---|---:|---:|---:|---:|---:|---:|
| 20261227 | 3.1071103439 | 2.9451773800 | -0.1619329639 | -0.0607010828 | 3754.80 | 106,538.8 |
| 20261228 | 3.1028023548 | 2.9505883679 | -0.1522139870 | -0.0570578936 | 3757.10 | 106,473.5 |
| 20261229 | 3.0975624099 | 2.9484668858 | -0.1490955241 | -0.0558889280 | 3743.10 | 106,871.8 |

All 6 paired runs VALID (3 candidate + 3 pinned baseline), `integrity_ok=true`,
`problems=[]`.

## 4. Aggregate and gate outcome

- Per-seed deltas: `[-0.1619329639, -0.1522139870, -0.1490955241]` nats; all
  strictly negative, worst seed -0.1490955241 < -0.01 threshold.
- Mean delta: **-0.1544141583 nats (-4.9771%)**; sd 0.0066955605; paired
  Cohen's dz **-23.06**; mean delta bpb -0.0578826348.
- Mean held-out loss: baseline 3.1024917029, candidate 2.9480775446, dense
  reference 3.3609843366. Delta vs dense: candidate -0.4129067920, baseline
  -0.2584926337; the combined arm improves on the already-confirmed modern
  block by a further -0.1544141583 nats (-4.98% relative to the modern
  baseline).
- Throughput: candidate mean 106,628.0 tok/s (3751.67 s) vs baseline mean
  109,134.3 tok/s (3665.53 s): ratio 0.977 tok/s, wall ratio 1.023 (+2.35%
  wall) - Muon adds only ~2.3% wall-clock overhead at matched tokens, unlike
  the ~2x attention cost of the modern block.
- Params: `modern` 63,027,047, `modern_muon` 63,027,047 (exact 0 delta);
  dense reference 63,389,184 (-0.57%).
- `gate_pass=true`, `all_deltas_negative=true`, `mean_delta_lte_threshold=true`,
  `aggregate_rc=0`; verdict **PASS**.

## 5. What this does and does not claim

- It confirms the combined modern+Muon arm on three fresh pre-registered seeds
  at matched parameter count and frozen evaluation; both components were
  previously confirmed independently, and this result shows they stack with a
  further ~5% relative held-out NLL reduction and negligible throughput cost.
- It does not isolate Muon's contribution on a non-modern baseline in this
  round, does not tune per-arm hyperparameters, and does not make capability,
  release, ASI/RSI or Terminal-Bench claims. No frozen-eval tuning was done.

## 6. Artifacts, archive and verification

- Local artifacts `modernmuonconf_artifacts/`: 31 files, 378,356 B; summary
  `modernmuonconf_summary.json` 104,518 B SHA-256
  `9da2ec77c9af42249f83733f4e356bfdde814bf05396256195b69d3b197df339`.
- Result meta (6 files, 232,279 B): `modernmuonconf_watch_done.json` 5,460 B
  SHA-256 `362941a1a14658b5f2487fb87013659408d7b875e4573931c82dcac85a4c63a9`;
  `modernmuonconf_artifacts_manifest.json` 5,661 B SHA-256
  `61992808aa4f17cadfd5838213c69b1be3b20383e034038bb288d0a2233f6fd6`;
  `modernmuonconf_aggregate.log` 3,932 B SHA-256
  `51c1bddf4197db86c2aa52e52a08645d6434eade71ec27c5c25d2a9eb02a36eb`;
  `modernmuonconf_watch.log` 41,568 B SHA-256
  `1ffa9e12e8ae037109119cd9b35c05424802680797cafe3363d442f241b2ceaf`;
  `modernmuonconf_results.tar.gz` 71,140 B SHA-256
  `efe86ed21ecaf001c55633f0ff5c7a548589f1508fa08102423032d01d706320`.
- Storage Box `/atomzero-archive/2026-12-27/modern_muon_confirmation/`:
  `modernmuonconf_artifacts/` (31 files, 378,356 B) and
  `modernmuon_result_meta/` (6 files, 232,279 B) = 37 files, 610,635 B.
  Recursive remote verification: missing `[]`, extra `[]`, size mismatches
  `[]`, SHA-256 mismatches `[]`; log
  `...\opencode\archive_modernmuon_2026-12-27.log` (`ARCHIVE_RC=0`,
  `ok=true` for both paths).
- Pod destroyed by watcher after successful download and `aggregate_rc=0`;
  `lium ps` confirmed removal. Confirmation only: permits proposing the
  combined arm for promotion/follow-up lines, no release claim.
