# Scale Protocol 63M -> 126M (Modern Block + Muon, corpus-v6) — S0 Frozen Prereg

Date: 2026-12-29. Status: **S0 prepare-only frozen package; NO GPU work, NO
Lium pod launched, NO training run executed, NO tuning/launch.** Local-only
(no push, no PR, no merge to `agent/dev`). This is a frozen scaling protocol,
not a release, capability, ASI/RSI or Terminal-Bench claim; any capability or
behavior claim requires separate frozen SFT/behavior gates after S4.

## 1. Branch, worktree, base, workspace and files

- Main repo (untouched): `C:/Users/biris/Desktop/opencode/ai gelistir/atom-zero-clean`
- Base commit: `aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b` (`agent/dev`,
  `docs(storage): record 2026-12-29 archive receipts`)
- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/scale_protocol_wt`
- Branch (local only): `research/scale-protocol-126m`; not merged to main.
- Pod workspace: `/workspace/scale126m`
- Bundle tar: `%TEMP%/opencode/scale_protocol_bundle.tar`
- Bundle build/meta/log dir: `%TEMP%/opencode/next_wave_scan_tmp/scale_protocol_build_tmp`
- Tokenizer note: `data/chat_en_bpe8k.json` is gitignored (`data/`) in the
  repo; the pinned copy (SHA `158f9fc2...`, 551,291 B) is included and pinned
  in every bundle/pins.json and verified by check_env/preflight.
- Config/doc prefix: `scale_protocol`
- Frozen configs (all in `research/`):
  - `scale_protocol_config.json` (umbrella)
  - `scale_protocol_s1_lr002_config.json`, `scale_protocol_s1_lr001_config.json`
  - `scale_protocol_s2_63m_config.json`, `scale_protocol_s2_126m_config.json`,
    `scale_protocol_s2_126m_lr001_config.json`
  - `scale_protocol_s3_63m_config.json`, `scale_protocol_s3_126m_config.json`,
    `scale_protocol_s3_126m_lr001_config.json`
  - `scale_protocol_s4_126m_config.json`, `scale_protocol_s4_126m_lr001_config.json`
- Frozen eval/data files: `research/scale_protocol_eval_manifest.json`,
  `research/jepa_newdirection_slices_manifest.json` (verbatim copy, SHA
  `54e9f4b0...`), `research/scale_protocol_eval_slices/*.bin` (8 frozen slices:
  six fresh domains + `dev_fineweb` + `e0_shard_last64`),
  `research/scale_protocol_seed_scan.json`.
- Harness: `research/scale_protocol_schema.py`, `scale_protocol_sampler.py`,
  `scale_protocol_eval.py`, `scale_protocol_train.py`,
  `scale_protocol_runner.py`, `scale_protocol_aggregate.py`,
  `scale_protocol_watch.py`, `build_scale_protocol_bundle.py`; tests
  `tests/test_scale_protocol.py`.
- Source closure unchanged from base `aebfc3f3`: `src/atomzero/{__init__,
  transformer,gated_deltanet,ttt_memory,muon,lora}.py` and
  `research/{__init__,train_dense_lm,eval_pretrain,adapter_runtime}.py`.

### 1.1 Frozen hashes

| File | raw/LF SHA-256 | canonical JSON SHA-256 |
| --- | --- | --- |
| `scale_protocol_s1_lr002_config.json` | `a4607fa347701a91f477173ad23f6bae69dd9536efe6554e12fcb5f313321f42` | `31f5080d1d33ff1d6fef79d5281ac44cc42041c3299d6402eee91dd850b4e193` |
| `scale_protocol_s1_lr001_config.json` | `2d29c9b6bd5cf17da537fddd550b4b87df9a34fa7b30596c5c504d82ff678c2f` | `65a6c01e4a04df06bed67252e330ccb900d3678a07f98712ae4dc277e4bad0f8` |
| `scale_protocol_s2_63m_config.json` | `4e61f1be362a122df5be1ec955174762e790fb55a11dcb77d386c7f7fb5d893b` | `085283591195567b5d5557d64e773dee6a4c1be5dca1d83c165cdf3aafdd4df6` |
| `scale_protocol_s2_126m_config.json` | `708d49d387196512c43d5e40f1fff39a0834c3b24aa05c39011be5cbf6454856` | `517c3beed22f5c32a020d5fd262844881ddf5cd841dcf3623b6099c62c3310f9` |
| `scale_protocol_s2_126m_lr001_config.json` | `94ce6a2594bcfab149bf59ea7645a4d34e50f7a383b290230065be1f575a19ed` | `b3d713d77598b4d2368a927d0e5ec55a286612164db6a7cc0ca5a2f4a6b421b9` |
| `scale_protocol_s3_63m_config.json` | `51775e4b6e74749930abec60fe549f27fa6965942be428dba23c6dd7b869400c` | `70c22c6c0d4afe07113cbdd62f7b5dc52c78c095b9e64a35017d8626cc3f096c` |
| `scale_protocol_s3_126m_config.json` | `e717ee7597f95ae2d92da95d51fb4930d9924a6b7c005b57e5dd6d04bf7c563f` | `26f8d534986c7e916b048a5288076d2285b37e2f0ff1fc875d9f73a641aac06d` |
| `scale_protocol_s3_126m_lr001_config.json` | `33ae1f06bdd5785dd53426f9965ccf04b90e1dc8940fcbae8196a17601aaf084` | `03367c50649cc745abcb2dbfdf6db34f161face93e39fb3b544fcd8a288717f5` |
| `scale_protocol_s4_126m_config.json` | `bf7705d15cc237b302a283fba6abecfa476dae6a0b3e27c4160957c2e1917817` | `8f9c5dcffe131c5c61503e5ac1fa752a3411537ffff88689700b99d2a17ef531` |
| `scale_protocol_s4_126m_lr001_config.json` | `0cb048df9e9ef6c085b50204fde585ff7c0caa610284ff7d8d8dc8b008be8ebc` | `daa42981b110e7c25690eb7ce9e7e6e94c5fbb3257a6d2ddf0ee6e2e72876488` |
| `scale_protocol_config.json` (umbrella) | `d6be3fc2201b4eca0e600189cf9798e5ab77ed94296c1a30de9e7592606dc061` | `263f0d90bde269c1d6fa0a799d1353f98beb761b340dad977b6d85b3d95e266e` |

- Source manifest canonical SHA-256:
  `a29f01397ef7c73dfcc7ded798338e375a737f5144798ae481ef4da9a79a334d`
- Eval manifest (`research/scale_protocol_eval_manifest.json`) raw SHA-256:
  `70f6cc99860d11aeeb28ac08a46979f8c196a466dad77f8b7dc5025c56d860b6`;
  canonical SHA-256:
  `19530d2e55f7227bad837a720e27e265d55a69cbbbbe3f46c9830c841396162b`
- Copied JEPA fresh-slices manifest raw SHA-256:
  `54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963`
  (verified against JEPA Round19 fix worktree commit
  `9fe4df6f4a5e85604041baeb084e93765c4caebf`; manifest introduced at
  `4cba3346acfc2799cbe6ba5c3cc3e017f6ed3050`)
- Tokenizer `data/chat_en_bpe8k.json` SHA-256:
  `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`
  (551,291 bytes, vocab 8192)
- Seed-scan receipt SHA-256:
  `7d50931aef8c854f648fcc63e0a0c63040f6e52902ccaef6ecc91c8093efe4b6`
- Slice SHA-256 pins: `dev_fineweb` `5a39fcd5...`, `fresh_code`
  `8803a2fe...`, `fresh_fineweb_far` `5a656ff5...`, `fresh_math`
  `43d59a3d...`, `fresh_smoltalk` `49690613...`, `fresh_ultrachat`
  `b397e50d...`, `fresh_wikitext` `56267ae4...`, `e0_shard_last64`
  `a255986459bcd273d390eff78bfec4a846423127ef751f1bcf66c1f0d590c11b`
  (full hashes in schema/eval manifest). All 8 slice files are 65,664 bytes =
  64 x 513 uint16 tokens, token ids in [0, 8192).

## 2. Model configs, exact parameter audit and recipe

### 2.1 Scale candidate (126M)

Modern block confirmed recipe, vocab 8192, seq 512: **12 layers, dim 896,
heads 14 (head_dim 64, RoPE even), SwiGLU ff 2496 (multiple of 64)**.
Exact parameter formula and CPU-verified count:

```
P = V*D + L*(4D^2 + 4D + 2*(D/H) + D*H + H + 2D + 3*D*F) + (L-1) + D
V=8192, D=896, H=14, F=2496, L=12  =>  P = 126,603,827 parameters
```

`TransformerLM(..., max_seq=512, causal_sdpa=True, modern_block=True)` CPU
audit: params = **126,603,827**; `config_dict()` equals the frozen
`expected_config_subset` exactly; `transformer_from_config(config_dict())`
round-trips to 126,603,827. Ratio vs 63M = 126,603,827 / 63,027,047 =
**2.008722x** (~2.009x), delta **+63,576,780** params. Architecture flags:
modern block preset (RoPE + RMSNorm + SwiGLU + QK-norm + value residual +
gated attention), causal SDPA; **no TTT, no speedrun tricks (smear/U-Net/bigram),
no GDN/hybrid, no logit softcap, no bigram hash, no learned positional
embedding**. `ttt={"enabled": False}`, `layer_types=["full"]*12`,
`linear_attn_ratio=0.0`, `hybrid_layers=None`.

### 2.2 Iso-token 63M control

Confirmed Modern+Muon **8 layers, dim 768, heads 12 (head_dim 64), ff 2048**,
vocab 8192, seq 512: **63,027,047 parameters** (formula/CPU/from_config
verified; `config_dict()` equals frozen subset; 2.008722x exactly the ratio
above). Trained on full corpus-v6 **2.531B tokens** = **19,317 steps** x
131,072 tokens/step = 2,531,917,824 tokens, same exclusions/recipe/eval.

### 2.3 Frozen recipe (identical across arms/phases; only geometry, steps, lr, resume differ)

- Optimizer CLI: `--modern-block --causal-sdpa --optimizer muon
  --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1
  --muon-scale standard` (Nesterov on by default; Muon lr 0.01 only in the
  pre-frozen S1 dev probe / alternate lr001 configs selected by the frozen S1
  rule).
- AdamW fallback group: lr **6e-4**, betas **(0.9, 0.95)**, weight decay
  **0.1**, eps 1e-8; both groups follow `lr_at` warmup **16** cosine to 0.1x
  base lr over `total_steps`; grad clip 1.0; fp16 autocast + GradScaler;
  pinned `--no-checkpoint` (no per-block gradient checkpointing).
- Sequence 512, batch 32 x grad_accum 8 = 256 chunks/step x 512 = **131,072
  tokens/step** (`--timeout` no; `--save-every 500`, `--log-every 10`).
- Causal SDPA via `--causal-sdpa`; trainer source pinned unchanged; sampler
  exclusion applied by wrapper `research/scale_protocol_train.py` which swaps
  only `train_dense_lm.ChunkSampler`.
- Seeded trainer init `--seed` per phase; S4 seed label 20270319 but on
  `--resume` trainer restores the S2 checkpoint's sampler/RNG/optimizer/scaler
  states (deterministic continuation of the S2 stream; no new random stream).

### 2.4 Primary path vs pre-registered batch16xaccum16 fallback

Memory planning estimates (report; not measured for 126M): 126M primary
batch32 x accum8 no-checkpoint ~16–18 GiB (63M measured 9.1 GiB; params/
optimizer ~2x, activations ~1.75x) fits 24 GiB with margin; fallback batch16 x
accum16 no-checkpoint ~11–13 GiB, **same 131,072 tokens/step** and same 256
chunk draws/step (identical data stream/seed/exclusions).

- **Primary path** (all fresh runs): batch 32, grad_accum 8,
  `--no-checkpoint`, peak target ≤21 GiB.
- **Pre-registered fallback trigger**: during the first 20 optimizer steps (or
  any CUDA OOM before step 20), if sampled `nvidia-smi` GPU `memory.used`
  ≥ **21,504 MiB** on 2 consecutive samples (2 s interval) or trainer raises
  CUDA OOM, the runner terminates the primary attempt, removes its partial
  checkpoint/log, records `primary_trigger.json`, and relaunches the same frozen
  run from scratch with batch 16 x grad_accum 16 no-checkpoint. If the fallback
  OOMs or triggers the memory threshold (or sustained tok/s < 40k), the phase
  fails (unrecoverable OOM abort). Batch path used is recorded in `run.json`.
- CPU-only smoke: preflight runs a tiny-dim CPU forward/backward/Muon step with
  exact recipe flags; CPU param audit confirms exact 126,603,827/63,027,047
  counts; no GPU smoke/training in S0.

## 3. Data, corpus verification, sampler exclusion and eval protocol

### 3.1 Full corpus-v6

- URL:
  `https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/resolve/main/tokens.bin`
- Exact size **12,000,007,500 bytes** = **6,000,003,750 uint16-le tokens**
  (vocab 8192, end/token id 2), SHA-256
  `76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`.
- **S0 did NOT download the 12GB corpus.** Local preflight validates the
  URL/size/SHA manifest and marks remote corpus verification required at pod
  launch. Pod preflight is fail-closed before training: download (or existing
  file) must pass exact size, streaming SHA-256, token count 6,000,003,750,
  and chunked uint16 token-id range [0, 8192). S0 HTTP evidence: `HEAD`
  returned 200 with `content-length: 12000007500`, `accept-ranges: bytes`,
  `etag: "f3e89eee66b1a21ed5b81270ba5eeb2a73fb6216ef71fc8463a5eb62c59425de"`;
  HTTP Range fetches of all 7 fresh slices (65,664 B each) returned 206 with
  `Content-Range .../12000007500` and SHA-256 equal to every manifest pin; E0
  Range fetch bytes `999933444-999999107` returned 65,664 B SHA
  `a255986459bcd273d390eff78bfec4a846423127ef751f1bcf66c1f0d590c11b`.
- Pod disk preflight requires ≥18 GiB free for 126M/S1 (≥16 GiB 63M, ≥20 GiB
  S4; report minimum ≥15 GiB); corpus + checkpoint ~1.6 GiB + artifacts fit.

### 3.2 Frozen scale eval manifest and primary metric

- Source: `research/jepa_newdirection_slices_manifest.json` (SHA
  `54e9f4b0...`) with 7 slices of 64x513 tokens; copied verbatim into package.
  Scale manifest adds `e0_shard_last64` and pins all 8 slice files under
  `research/scale_protocol_eval_slices/`. The 8 pinned slice `.bin` files
  (525,312 bytes total) are included in package/bundle; the original manifest
  JSON, slice bins and tokenizer are all pinned.
- **ONE primary scale metric pre-frozen**: **`fresh_macro_nll`** = equal-weight
  macro mean (`math.fsum(losses)/6`) of token-mean cross-entropy NLL over the
  six fresh domain slices `fresh_code`, `fresh_fineweb_far`, `fresh_math`,
  `fresh_smoltalk`, `fresh_ultrachat`, `fresh_wikitext` (each 64 windows x 512,
  token-mean CE matching `research/eval_pretrain.py` / `evaluate_bpb`).
- **Co-primary / required report**: **`e0_nll`** = exact
  `eval_pretrain.py --windows 64 --seq 512` protocol on the last 64 windows of
  the 1GB corpus-v6 shard; frozen as `e0_shard_last64.bin` = corpus-v6 token
  range `[499,966,722, 499,999,554)`, byte range `[999,933,444, 999,999,107)`,
  65,664 B, SHA `a2559864...`; derivation verified
  `starts = arange(0, 500000000-512-1, 513)[-64:]` first 499,966,722, last
  start 499,999,041, end exclusive 499,999,554. E0 must be finite/valid and is
  reported with delta; the gate decision uses the pre-registered primary
  `fresh_macro_nll` (E0 is co-primary/required report, not a second tuned gate).
- `dev_fineweb` (token range `[1,000,000,000, 1,000,032,832)`) was used by
  JEPA Stage0 only; for scale it is diagnostic-only (reported; not in primary
  macro; not used for tuning). All six fresh domains were reserved fresh for
  Stage1 and never used for scale tuning. All 8 ranges are pairwise disjoint;
  all 7 source-manifest slices lie at token ≥1,000,000,000 (outside the JEPA
  Stage0 1GB shard `[0, 500,000,000)`); E0 lies inside `[0, 500,000,000)` and
  is explicitly excluded from scale training. Freshness/overlap checks are
  enforced in schema, manifest validation and tests.
- S2/S3/S4 score all 8 slices fail-closed (manifest byte size, offsets,
  SHA-256, token range, token ids <8192) and report all per-slice NLL/ppl/bpb,
  primary fresh macro, E0 co-primary, throughput/memory/checkpoint diagnostics.
  No tuning on frozen eval.

### 3.3 Scale-specific sampler chunk exclusion

`research/scale_protocol_sampler.py` removes every 513-token chunk whose token
span overlaps any of the 8 frozen ranges (7 slices + E0) before the seeded
epoch permutation. `research/scale_protocol_train.py` patches only
`train_dense_lm.ChunkSampler` at runtime; pinned trainer source is unchanged.
With an empty exclusion set the sampler is bit-identical to baseline
`ChunkSampler` (starts/val/train/permutation/state; default-off parity test).

Exact arithmetic on corpus-v6 (`data_len=6,000,003,750`, seq 512, chunk 513):

| Quantity | Value |
| --- | ---: |
| total chunks (`np.arange(0, len-513, 513)`) | 11,695,913 |
| held-out sampler val chunks (last 64) | 64 |
| base train chunks | 11,695,849 |
| excluded overlap chunks (7 slices x 65 + E0 x 64) | **519** |
| train chunks after exclusion | **11,695,330** |
| trailing tokens below one 513 chunk | 381 (unsampled; < one chunk) |
| S1 / S2-S3 chunk draws (763 / 19,317 steps x 256) | 195,328 / 4,945,152 |
| 6B schedule chunk draws (45,777 x 256) | 11,718,912 |
| epoch-2 wrap chunks for 6B schedule | 23,582 (0.2016% of epoch; reshuffled by sampler) |
| E0 / fresh slice chunk overlap | E0 64 chunks (aligned 974,594..974,657); each fresh/dev slice 65 chunks (start misaligned to 513 grid) |

The 6B `45,777`-step schedule covers 6,000,082,944 token positions; it needs
23,582 more chunk draws than one filtered epoch, so `ScaleChunkSampler` wraps
seamlessly into epoch 2 (reshuffle via restored RNG state; the last 381 tokens
are shorter than one 513-token chunk). For mid-epoch deterministic resume with
exclusions, `state()` includes the filtered epoch `order` (plus
`train_chunks`); `load()` restores it exactly. Without exclusions state dict is
identical to baseline `ChunkSampler` (no default behavior change). Unit tests
cover chunk boundaries (aligned/misaligned ranges), synthetic small corpora,
no self-overlap, epoch wrap, restart determinism, state/load parity, and that
no excluded or sampled non-excluded train chunk overlaps any frozen eval range.

### 3.4 Eval runner adaptation (CPU-testable)

`research/scale_protocol_eval.py` supports `--device cpu|cuda` (never requires
GPU), loads frozen manifest/slices/tokenizer/checkpoint fail-closed, computes
per-slice token-mean NLL/ppl/bpb and windows SHA-256, primary fresh macro and
E0 co-primary, and validates checkpoint config/params/optimizer metadata when
`--config` is passed. S1 uses `--mode dev_tail64_only_non_gate`: token-mean CE
on the last 64 513-token chunks of corpus-v6 (chunk indices 11,695,849..11,695,912;
token range `[5,999,970,537, 6,000,003,369)`, 32,768 target tokens), disjoint
from all frozen slices, never scoring frozen gate slices for S1. Manifest
offset/size/hash/token-id corruption fails closed.

## 4. Frozen staged phases (prepare-only; S0 launches nothing)

Budget planning price $0.30/h RTX 4090 24GB (observed $0.25–0.30/h); one pod at
a time across all phases; S0 CPU cost $0; no pods active/launched.

| Phase / config(s) | Seed | Steps x tokens/step = tokens | Pod name | Pre-frozen cap / TTL | Est. wall / cost |
| --- | ---: | --- | --- | --- | --- |
| S1 smoke/LR-dev: `s1_lr002` (default) then optional `s1_lr001` probe | 20270317 | 763 x 131,072 = 100,007,936 per arm | `atomzero-scale126m-s1` | **$1.50 / 4 h** (one pod, both arms sequential, shared download) | 0.4–0.6 h train/arm; 1.0–2.7 h total; $0.30–0.80 |
| S2 control 63M: `s2_63m` | 20270317 | 19,317 x 131,072 = 2,531,917,824 | `atomzero-scale126m-s2-63m` | **$3.50 / 10 h** | ~4.38 h train, ~5 h; $1.47 |
| S2 candidate 126M: `s2_126m` (default lr0.02; alt `s2_126m_lr001` if S1 selects lr0.01) | 20270317 | 19,317 x 131,072 = 2,531,917,824 | `atomzero-scale126m-s2-126m` | **$5.50 / 16 h** | ~9.4 h train, ~10–10.5 h; $3.0–3.2 |
| S3 optional pair 63M + 126M (fresh prereg configs; only if S2 PASS) | 20270318 | same as S2 per arm | `atomzero-scale126m-s3-63m`, `atomzero-scale126m-s3-126m` | **$1.75 / 8 h** + **$3.25 / 14 h** = $5.00 total cap | ~15 h; ~$4.5 total |
| S4 optional 126M continuation (only after S2 PASS; if S3 executed, S3 PASS) | 20270319 | 45,777 total steps = 6,000,082,944 token positions (+26,460 steps / 3,468,165,120 tokens) | `atomzero-scale126m-s4-126m` | **$6.50 / 18 h** | ~12.85 h train, ~13.5 h; ~$4.1 |

Worst-case planned caps S1–S4: 1.50 + 3.50 + 5.50 + 1.75 + 3.25 + 6.50 =
**$22.00** (≤ ~$20–22); typical S1+S2+S4 ≈ **$10–12**. S3/S4 are optional
depending budget/gates. All caps/TTLs are also in each frozen config and
enforced at launch (`lium --budget/--ttl`) and by the watcher.

### 4.1 S1 frozen dev decision rule (S2 lr selection; no frozen eval)

S1 runs on one pod sharing the corpus download: arm 1 `s1_lr002` (muon lr
0.02 default recipe), arm 2 `s1_lr001` (muon lr 0.01 pre-frozen probe), 763
steps each, batch path fallback rule above, **dev metric = `dev_tail64_nll`**
(last 64 non-overlapping 513-token chunks of corpus-v6, token range
`[5,999,970,537, 6,000,003,369)`, 32,768 tokens; same `evaluate_bpb` x/y
protocol; explicitly NOT a frozen gate slice). Frozen gate slices are excluded
from training and are not scored in S1; no tuning on frozen eval.

Deterministic rule (`schema.s1_select_lr`): let `delta = dev_nll(lr0.01) -
dev_nll(lr0.02)`. Select **lr0.01** iff both arms are VALID, finite and
`delta <= -0.01 + 1e-12` (i.e., improvement ≥ 0.01 nats with +1e-12 boundary
tolerance); otherwise select default **lr0.02**. If lr0.01 probe is missing,
invalid or non-finite, default lr0.02 (phase still VALID if lr0.02 VALID). If
lr0.02 is invalid/non-finite -> S1 NO-DATA, S2 blocked. S2 126M uses
`s2_126m` (lr0.02) unless S1 selects lr0.01, in which case it uses the
pre-frozen alternate `s2_126m_lr001`; S3/S4 have matching pre-frozen lr001
alternates. S1 abort rules: non-finite loss, unrecoverable OOM (fallback also
fails), sustained tok/s <40,000 (2 consecutive logged intervals after step 10),
loss divergence, TTL/spend cap.

### 4.2 S2/S3 paired scale screen gate

Run order: **S2-63m control first; if control is invalid/NO-DATA do not launch
S2-126m**; then S2-126m selected variant (sequential, one pod at a time;
cap/TTL per config). S3 optional repeat of both runs with fresh seed 20270318
only if S2 PASS (fresh prereg configs; also 63m first). Gate semantics
identical for S2 and S3:

- Both runs must be VALID, finite, exact schema/config/pin/params/seed/corpus/
  eval-manifest/sampler exclusion; all 8 slices scored/hash-verified; E0
  co-primary finite/valid. Any schema/config/pin/param/seed/corpus/eval/missing
  mismatch or non-finite -> **NO-DATA**, never PASS.
- `delta = fresh_macro_nll(126M) - fresh_macro_nll(63M@2.532B)`.
- **PASS (PROMOTE)** iff `delta <= -0.05 + 1e-12` nats (i.e., 126M eval loss ≤
  63M@2.532B loss − 0.05 nats, +1e-12 pass-direction tolerance at boundary);
  otherwise **NO-GO**; FAIL -> record NO-GO and **do not spend 6B continuation**.
- Record throughput, peak memory, batch path/fallback trigger, all slice/E0
  diagnostics, checkpoint metadata. No tuning on frozen eval.

### 4.3 S3 optional paired confirmation gate

Same paired gate as S2 (both VALID/finite; `delta <= -0.05 + 1e-12`), fresh
seed 20270318, fresh frozen configs. Only if S2 PASS; optional depending
budget. If S3 is executed, S4 requires S3 PASS as well; if S3 is skipped due to
budget, S4 may proceed on S2 PASS.

### 4.4 S4 optional 6B continuation protocol and gate

- Precondition: S2 PASS (and S3 PASS if S3 executed); optional depending budget.
- Seed label 20270319; resumes the matched S2 126M checkpoint (`model.pt`,
  step **19,317**, seen **2,531,917,824**, sha256 recorded in S2
  `checkpoint_meta.json`/`run.json`; lr002 variant resumes `s2_126m`, lr001
  resumes `s2_126m_lr001`), extends total schedule to **45,777** steps
  (`--resume --steps 45777 --total-steps 45777`; cosine warmup 16 over total
  45,777; same base lrs/recipe; final seen 6,000,082,944). Trainer restores
  optimizer/scaler/sampler/torch RNG states; S4 preflight fail-closed validates
  step/config/optimizer/base_lr/warmup/sampler/scaler/RNG presence and recorded
  checkpoint SHA if available.
- Checkpoint saved every **500** steps; resume validation recorded in
  `run.json`; final checkpoint ~1.6 GB slim `model.pt` downloaded/verified by
  watcher and optionally uploaded to private HF repo
  `byjameson/atomzero-scale126m-checkpoints` (path `s2_126m/model.pt`,
  `s3_126m/model.pt`, `s4_126m/model.pt` or `_lr001` variants; the matching
  `checkpoint_meta.json` is uploaded/downloaded as the sibling
  `<dir>/checkpoint_meta.json`; requires HF_TOKEN; upload metadata recorded,
  local checkpoint SHA-256 verified).
- **Executable S4 checkpoint handoff (fail-closed):** the S2 watcher verifies
  and archives the final step-19317 checkpoint as
  `$WATCH\s2\checkpoints\s2_126m\model.pt` + `checkpoint_meta.json` (or
  `s2_126m_lr001` variant). Before S4 launch,
  `research/build_scale_protocol_bundle.py --s4-handoff-tar` validates the
  frozen base bundle tar and the S2 `checkpoint_meta.json` (matched
  `phase_key`/step 19317/seen 2,531,917,824/126M config/optimizer recipe,
  file bytes + SHA-256) and builds the dynamic S4 launch tar
  `$TEMP\opencode\scale_protocol_s4_handoff.tar` containing the exact frozen
  bundle plus only `checkpoints/resume/model.pt` and
  `checkpoints/resume/checkpoint_meta.json`. The S4 launcher extracts that
  tar; `check_env.py --phase s4_*` allowlists only that exact runtime pair
  (plus launcher `READY`, removed by start scripts) and fails fast on
  missing/malformed/mismatched pair. The runner's pod preflight validates the
  full S2 checkpoint (`config`, `optimizer_name=muon`, saved + live
  optimizer-group metadata, `base_lr=0.0006`, `warmup=16`, step 19317, seen
  2,531,917,824, optimizer/sampler/scaler/torch-RNG states, `total_steps`
  19317, and file SHA-256 == S2 `checkpoint_meta.json` sha) **before corpus
  download**, and fails closed with clear error if absent/invalid. Private-HF
  fallback requires HF_TOKEN and downloads both `model.pt` and sibling
  `checkpoint_meta.json`; no unbound resume is accepted. An existing
  intermediate S4 checkpoint in `checkpoints/s4_*` is accepted only with
  `resume_origin.json` binding it to the exact S2 origin sha/meta; otherwise
  fail closed.
- Gate binding: `delta = fresh_macro_nll(final@45,777) - fresh_macro_nll(mid@19,317
  from the matched S2 126M eval)`; **PASS** iff final finite, all
  slices/diagnostics valid, resume validation ok and `delta <= -0.08 + 1e-12`
  nats (final loss ≤ 2.532B loss − 0.08 nats); otherwise NO-GO; any
  invalid/non-finite/resume/slice/schema mismatch -> NO-DATA. S4
  `run.json.resume_validation` records `from_phase` (`s2_126m` or
  `s2_126m_lr001`), exact `start_step=19317`, `start_seen=2531917824`,
  `start_sha256` (S2 checkpoint file sha256), `origin_meta_sha256`,
  `final_step=45777`, `final_seen=6000082944` and final checkpoint sha256; the
  aggregate gate requires the prior S2 126M artifacts (run/eval) to exist and
  binds `resume_validation.start_sha256 == S2 run checkpoint sha256` and the
  baseline step/tokens (`19317`/`2531917824`), matched `from_phase`/lr and
  model config. Missing prior S2 artifacts or any mismatch/absence fails
  closed with explicit NO-DATA problems (never silently continues; S3 is not
  accepted as the resume baseline). S4 PASS still requires separate
  SFT/behavior gates; **no capability/ASI/RSI/release claim**.

### 4.5 Watcher / abort / destroy / archive protocol

`research/scale_protocol_watch.py --phase <phase> --pod-info <json>
--out-dir <archive_dir>` (default out-dir `%TEMP%/opencode/scale_protocol_watch/<group>`;
keep S2/S3 paired phases in the same group out-dir so the 126M watcher can
aggregate against the archived 63M control; S4 uses sibling `s2` baseline
artifacts root or `--baseline-artifacts-root`).

- Verifies pod identity/name matches frozen budget pod name; refuses to touch
  unrelated pods.
- Polls remote `status_<key>.json`, `runner.log`, `train_log.jsonl`; **requires
  fail-closed corpus evidence in status** (`corpus_verified=true`, exact SHA/
  bytes/tokens/token-id range) and free disk ≥ config minimum once
  training/evaluating/complete.
- Monitors abort rules: non-finite train/val loss; loss >30 or divergence
  > max(2x best, best+5) for 3 logged rows after step 50; S1 tok/s <40k for 2
  consecutive intervals after step 10; all phases rolling 5-interval mean
  <40k after step 20; TTL timeout (≤ frozen TTL; watcher default equals TTL);
  spend cap (`elapsed_hours * pod_price >= cap_usd`, plus lium `--budget`).
  On trigger: kills runner/trainer over SSH, downloads diagnostics/logs
  (excluding `.pt`), destroys pod immediately, verifies absence via
  `lium ps --json`, writes failed receipt. Runner itself also enforces the same
  health rules + primary memory/OOM fallback trigger.
- On completion: verifies remote required artifacts exist; downloads only
  result JSONs/logs tar (no `.pt` inside artifacts) and, for `s2_126m*`,
  `s3_126m*`, `s4_126m*`, the final slim `checkpoints/<pk>/model.pt` (~1.6 GB)
  verified by size/SHA-256 against `checkpoint_meta.json` (up to 3 attempts);
  validates run/eval inspect schema; destroys pod immediately via
  `lium rm --name-only <huid> -y` and verifies identity absence from
  `lium ps --json`; runs local aggregate; writes archive receipt
  `<out-dir>/receipts/<phase>_receipt.json` + `<phase>_watch_done.json`
  (pod identity, removal/ps evidence, downloaded files SHA-256, checkpoint SHA,
  aggregate result/gate, budget/monitor). Never claims success without verified
  pod absence. `--recover-local` supports recovery after a crash when pod
  absence is verified.

## 5. Seed allocation and freshness scan (fail-closed)

Allocation reserve D (planning report lines 484-487): screen **20270317**,
optional paired confirmation **20270318**, optional 6B continuation **20270319**,
spare **20270320–20270331**. Our configs use only 20270317/18/19 (spares
unallocated). No overlap with JEPA pilot seeds 20261251–20261253 / reserved
Stage1 20261261–20261263 or other packages' ranges (`20261226-20261232`,
`20270101-20270107`, `20270108-20270110`, `20270115-20270118`,
`20270123-20270126`, `20270131-20270203`, `20270204-20270223`,
`20270224-20270316`; config_sweep_2 uses 20270313–20270316).

Fail-closed scan 2026-12-29 (receipt `research/scale_protocol_seed_scan.json`,
SHA `7d50931a...`): ripgrep text scan (2 MB max, hidden/no-ignore, 15 text
globs, excluding vcs/cache dirs) across main repo, all registered worktrees,
unregistered temp `*_wt` dirs, and recursive `%TEMP%/opencode` (excluding
`next_wave_scan_tmp`, this package worktree and build temp) = 74 roots +
`git log --all --oneline -G` history. The broad allocation-block regex
`202703(1[7-9]|2[0-9]|3[01])` scanned 74 roots (1526.7 s) + git history: 0
history commits; only 14 planning-range hits in the concurrent
`config_sweep_2_wt` package mentioning block end `20270331` in
`20270224-20270331` (its own allocation 20270313–20270316); every hit line was
inspected and none matches the exact requested-seed regex
`202703(1[7-9]|20)` -> **0 exact requested-seed hits, 0 external collisions,
0 real collisions**; planning report hits in `next_wave_scan_tmp` are expected
allocation planning only and excluded. **No seed shift.** Preflight verifies
the receipt SHA/zero-collision fields fail-closed; tampered receipt/config
fails preflight. Fallback rule if a future real collision appears: stop/report
or shift to the next contiguous unused 4-seed block ≥20270320 with documented
scan before launch.

## 6. Bundle, pins, check_env and launcher-compatible wrappers

`research/build_scale_protocol_bundle.py` builds a deterministic
gzip-compressed tar (`/workspace/scale126m` layout, sorted entries, mtime 0,
uid/gid 0, no build timestamp in tar/pins) containing the 10 frozen configs +
umbrella, eval manifest, copied slices manifest, seed receipt, 8 frozen slice
bins, 8 harness modules, 10 pinned source-closure files, tokenizer, generated
`check_env.py`, start/status wrappers, and `pins.json`; **no 12GB corpus**.
Pins cover all 66 non-pins files (+ `pins.json` = 67 tar members); config
raw/LF/canonical hashes, source manifest/source files, eval manifest/slices,
seed receipt, tokenizer and slice files are verified by both builder and
`check_env.py`. `check_env.py --skip-cuda --skip-torch` validates pins/
manifests/configs/slices/source/tokenizer/seed receipt/param formulas without
GPU and marks the 12GB corpus remote check required at pod launch; without
skip flags it also requires Python/torch/numpy/tokenizers, CUDA, ≥22,000 MiB
GPU and free disk (phase minimum). `runner --preflight-only` additionally
validates config schema/hashes, bundle pins, eval/slice files, seed-scan
receipt, exact CPU `TransformerLM` params/config/from_config for the phase's
model, trainer CLI flag acceptance, eval `--help` flags and a tiny CPU
forward/backward/Muon step; it never requires GPU or downloads the corpus.

Launcher-compatible wrappers (used by `%TEMP%/opencode/x_run_combo_pod.ps1`,
which runs `bash $StartScript` with no args, cwd `/workspace/scale126m`, and
`python $StatusScript --workspace /workspace/scale126m`):

- Start scripts: `start_scale_protocol_s1.sh` (one pod runs lr002 then lr001),
  `start_scale_protocol_s2_63m.sh`, `start_scale_protocol_s2_126m.sh`,
  `start_scale_protocol_s2_126m_lr001.sh`, `start_scale_protocol_s3_63m.sh`,
  `start_scale_protocol_s3_126m.sh`, `start_scale_protocol_s3_126m_lr001.sh`,
  `start_scale_protocol_s4_126m.sh`, `start_scale_protocol_s4_126m_lr001.sh`
  (plus generic `start_scale_protocol.sh <phase>` and per-arm wrappers).
  Each dedicated script embeds `WS=/workspace/scale126m`, first removes the
  launcher marker with `rm -f "$WS/READY"`, runs
  `python check_env.py --bundle "$WS" --pins "$WS/pins.json" --phase <key>`,
  then `nohup python research/scale_protocol_runner.py --phase <key>
  --workspace "$WS" > runner_<key>.out 2>&1 &` and prints
  `STARTED_PID ... PHASE_KEY ... WORKSPACE /workspace/scale126m`. The launcher
  helper (`x_run_combo_pod.ps1`) touches `$RemoteWs/READY` after extraction;
  `check_env.py` tolerates exact `READY` as a launcher marker and (for
  `s4_*` phases only) the exact preplaced pair
  `checkpoints/resume/model.pt` + `checkpoints/resume/checkpoint_meta.json`
  (metadata/sha validated fail-fast), while still rejecting any other
  unpinned extra file (e.g. `extra.txt`) with exit 2.
- Status scripts: `status_scale_protocol.py` and
  `status_scale_protocol_{s1,s2_63m,s2_126m,s2_126m_lr001,s3_63m,s3_126m,
  s3_126m_lr001,s4_126m,s4_126m_lr001}.py`; embed
  `DEFAULT_WORKSPACE='/workspace/scale126m'` and `DEFAULT_PHASE_KEY`, accept
  `--workspace`; print status JSON/runner tails/artifacts/checkpoint inventory.
- Runner status callback: `state` is authoritative and written last; legacy
  `extra["state"]` values are ignored and cannot accumulate stale
  `training`/`evaluating` state, so final status JSON has `state="complete"`
  (or `"failed"`) with `stage="complete"`/failure stage and the watcher's
  terminal completion check (`state == "complete"`) triggers correctly for
  both S2/S4 and grouped S1.
- Watcher pod-info loading: accepts UTF-8 with or without BOM
  (`utf-8-sig`; Windows PowerShell 5.1 `Set-Content -Encoding UTF8` writes a
  BOM) and accepts the launcher `{"pod": {...}}` wrapper, a single-pod list,
  or a direct pod object; validates name/id/huid/ip/port fail-closed. On
  `pod_info_error` it best-effort removes an orphan only when exactly one pod
  in `lium ps --json` has the frozen expected pod name (verifies absence;
  ambiguous/absent cases only warn and never touch unrelated pods) and records
  the cleanup outcome/warning in the failed receipt.
- Runner phases: `s1` (group), and each single phase key; dedicated per-phase
  runner args embedded in each start script; outputs under
  `/workspace/scale126m/artifacts/<phase_key>/{run.json,eval.json,summary.json,
  checkpoint_meta.json,train_log.jsonl}` + `status_<key>.json` /
  `checkpoints/<phase_key>/model.pt`. S4 resume handoff/outputs additionally
  include `checkpoints/resume/{model.pt,checkpoint_meta.json}` (validated
  S2 origin), `checkpoints/<phase_key>/resume_origin.json`,
  `run.json.resume_validation` binding `from_phase`/`start_step=19317`/
  `start_seen`/`start_sha256` (origin S2 checkpoint sha256)/`origin_meta_sha256`/
  `final_sha256`, and `checkpoint_meta.json` resume origin fields; the
  aggregate gate fails closed with clear NO-DATA problems if prior S2
  run/eval artifacts are absent or the resume sha does not bind to the S2
  step-19317 checkpoint.

## 7. Pre-registered launch / watcher command checklist (NOT EXECUTED IN S0)

**S0 is CPU-only and none of the commands below were run; zero pods were
launched. Do not launch until architecture lock + main-agent budget
authorization + Lium availability are confirmed.** One pod at a time; wait for
watcher receipt `pod_removed_verified=true` before launching the next pod.
Run the commands from the package worktree root.
`$LAUNCH = "$env:TEMP\opencode\x_run_combo_pod.ps1"`;
`$TAR = "$env:TEMP\opencode\scale_protocol_bundle.tar"`;
`$TAR_S4 = "$env:TEMP\opencode\scale_protocol_s4_handoff.tar"`;
`$BUNDLE_SHA = "13b3766342db6407fcd16a6de42b0ee22d0af2718d5cc64756393a2f8a29da55"`;
`$RS = "/workspace/scale126m"`;
`$WATCH = "$env:TEMP\opencode\scale_protocol_watch"`.

The launcher helper's `Set-Content -Encoding UTF8` does not create missing
parent directories and fails non-terminating under
`$ErrorActionPreference = "Continue"`, and the helper leaves a pod running
when it exits non-zero (1-5; e.g. start-script `check_env` failure exits 5).
Every command below therefore creates the `$WATCH\sN` parent **before** calling
`-InfoPath "$WATCH\sN\..."`, verifies the info JSON exists, and cleans up the
pod by exact frozen name on helper/start failure. Define once per PowerShell
session:

```powershell
function Remove-FailedPod([string]$PodName) {
  $raw = lium ps --json 2>$null
  $Pods = @()
  if ($raw) { $Pods = @($raw | ConvertFrom-Json) }
  $m = @($Pods | Where-Object { $_.name -eq $PodName })
  if ($m.Count -eq 1) {
    $huid = if ($m[0].huid) { $m[0].huid } else { $m[0].id }
    lium rm --name-only "$huid" -y
  } elseif ($m.Count -gt 1) {
    Write-Warning "ambiguous pods named $PodName; manual cleanup required"
  }
  $raw2 = lium ps --json 2>$null
  $left = @()
  if ($raw2) { $left = @($raw2 | ConvertFrom-Json | Where-Object { $_.name -eq $PodName }) }
  if ($left.Count -gt 0) { throw "pod $PodName still present after cleanup" }
}
```

If any `& $LAUNCH` exits non-zero, `lium_up_*.json` is missing, or the start
script fails (`START rc=...`/exit 5), run `Remove-FailedPod '<pod-name>'` and
verify `lium ps --json` has no pod with that frozen name before retrying; the
watcher is not started until `lium_up_*.json` exists and the start script
printed `STARTED_PID`.

1. **S1** (cap $1.50, TTL 4h; pod `atomzero-scale126m-s1`; runs lr002 then
   lr001 on non-gate chunks; record `s1_decision.json`):
   ```
   New-Item -ItemType Directory -Force -Path "$WATCH\s1" | Out-Null
   & $LAUNCH -PodName atomzero-scale126m-s1 -TarPath $TAR -RemoteWs $RS `
     -StartScript start_scale_protocol_s1.sh -StatusScript status_scale_protocol_s1.py `
     -InfoPath "$WATCH\s1\lium_up_s1.json" -Ttl 4h -Budget 1.50
   if ($LASTEXITCODE -ne 0 -or -not (Test-Path "$WATCH\s1\lium_up_s1.json")) {
     Remove-FailedPod 'atomzero-scale126m-s1'; throw "launch failed for s1"
   }
   python research/scale_protocol_watch.py --phase s1 `
     --pod-info "$WATCH\s1\lium_up_s1.json" --out-dir "$WATCH\s1"
   ```
   Read `artifacts/s1/s1_decision.json`: selected lr0.02 -> use `s2_126m`;
   selected lr0.01 -> use `s2_126m_lr001`. NO-DATA -> stop/block.
2. **S2 control 63M** (cap $3.50, TTL 10h; pod `atomzero-scale126m-s2-63m`;
   must be VALID before S2-126M):
   ```
   New-Item -ItemType Directory -Force -Path "$WATCH\s2" | Out-Null
   & $LAUNCH -PodName atomzero-scale126m-s2-63m -TarPath $TAR -RemoteWs $RS `
     -StartScript start_scale_protocol_s2_63m.sh -StatusScript status_scale_protocol_s2_63m.py `
     -InfoPath "$WATCH\s2\lium_up_s2_63m.json" -Ttl 10h -Budget 3.50
   if ($LASTEXITCODE -ne 0 -or -not (Test-Path "$WATCH\s2\lium_up_s2_63m.json")) {
     Remove-FailedPod 'atomzero-scale126m-s2-63m'; throw "launch failed for s2_63m"
   }
   python research/scale_protocol_watch.py --phase s2_63m `
     --pod-info "$WATCH\s2\lium_up_s2_63m.json" --out-dir "$WATCH\s2"
   ```
3. **S2 candidate 126M** (cap $5.50, TTL 16h; pod `atomzero-scale126m-s2-126m`;
   use lr002 default or lr001 alternate per S1; save/verify final slim
   checkpoint for S4; paired gate computed by watcher after download):
   ```
   New-Item -ItemType Directory -Force -Path "$WATCH\s2" | Out-Null
   & $LAUNCH -PodName atomzero-scale126m-s2-126m -TarPath $TAR -RemoteWs $RS `
     -StartScript start_scale_protocol_s2_126m.sh -StatusScript status_scale_protocol_s2_126m.py `
     -InfoPath "$WATCH\s2\lium_up_s2_126m.json" -Ttl 16h -Budget 5.50
   if ($LASTEXITCODE -ne 0 -or -not (Test-Path "$WATCH\s2\lium_up_s2_126m.json")) {
     Remove-FailedPod 'atomzero-scale126m-s2-126m'; throw "launch failed for s2_126m"
   }
   python research/scale_protocol_watch.py --phase s2_126m `
     --pod-info "$WATCH\s2\lium_up_s2_126m.json" --out-dir "$WATCH\s2"
   ```
   (If S1 selected lr0.01, substitute `start_scale_protocol_s2_126m_lr001.sh`,
   `status_scale_protocol_s2_126m_lr001.py`, `--phase s2_126m_lr001`; same pod
   name/caps/info path.) Gate: both VALID/finite and
   `fresh_macro_nll(126M) <= fresh_macro_nll(63M) - 0.05 + 1e-12` -> PASS;
   FAIL -> NO-GO, do not launch S4. Aggregate CLI:
   `python research/scale_protocol_aggregate.py --phase s2 --workspace <wt> --artifacts-root "$WATCH\s2\archive\artifacts"`.
   Confirm `result == "PASS"` before any S4 handoff; the S2 watcher archive
   contains `$WATCH\s2\archive\artifacts\s2_126m\{run,eval,summary,checkpoint_meta}.json`
   and `$WATCH\s2\checkpoints\s2_126m\{model.pt,checkpoint_meta.json}`
   (`s2_126m_lr001` variant when lr001 selected).
4. **S3 optional paired confirmation** (seed 20270318; ONLY if S2 PASS;
   optional depending budget; caps $1.75/8h and $3.25/14h; one pod at a time;
   same gate semantics):
   ```
   New-Item -ItemType Directory -Force -Path "$WATCH\s3" | Out-Null
   & $LAUNCH -PodName atomzero-scale126m-s3-63m -TarPath $TAR -RemoteWs $RS `
     -StartScript start_scale_protocol_s3_63m.sh -StatusScript status_scale_protocol_s3_63m.py `
     -InfoPath "$WATCH\s3\lium_up_s3_63m.json" -Ttl 8h -Budget 1.75
   if ($LASTEXITCODE -ne 0 -or -not (Test-Path "$WATCH\s3\lium_up_s3_63m.json")) {
     Remove-FailedPod 'atomzero-scale126m-s3-63m'; throw "launch failed for s3_63m"
   }
   python research/scale_protocol_watch.py --phase s3_63m `
     --pod-info "$WATCH\s3\lium_up_s3_63m.json" --out-dir "$WATCH\s3"
   New-Item -ItemType Directory -Force -Path "$WATCH\s3" | Out-Null
   & $LAUNCH -PodName atomzero-scale126m-s3-126m -TarPath $TAR -RemoteWs $RS `
     -StartScript start_scale_protocol_s3_126m.sh -StatusScript status_scale_protocol_s3_126m.py `
     -InfoPath "$WATCH\s3\lium_up_s3_126m.json" -Ttl 14h -Budget 3.25
   if ($LASTEXITCODE -ne 0 -or -not (Test-Path "$WATCH\s3\lium_up_s3_126m.json")) {
     Remove-FailedPod 'atomzero-scale126m-s3-126m'; throw "launch failed for s3_126m"
   }
   python research/scale_protocol_watch.py --phase s3_126m `
     --pod-info "$WATCH\s3\lium_up_s3_126m.json" --out-dir "$WATCH\s3"
   ```
   (lr001 variants analogous if S1 selected lr0.01; paired aggregate
   `--phase s3 --artifacts-root "$WATCH\s3\archive\artifacts"`.)
5. **S4 optional 6B continuation** (seed label 20270319; ONLY after S2 PASS
   and, if S3 executed, S3 PASS; optional depending budget; cap $6.50,
   TTL 18h; pod `atomzero-scale126m-s4-126m`; requires the verified matched S2
   126M step-19317 checkpoint+meta; final gate delta <= -0.08 + 1e-12):
   ```
   # Build/verify the dynamic S4 handoff tar from the verified S2 checkpoint:
   # fails closed on S2 meta/config/optimizer/step/seen/file SHA mismatch.
   New-Item -ItemType Directory -Force -Path "$WATCH\s4" | Out-Null
   python research/build_scale_protocol_bundle.py --s4-handoff-tar "$TAR_S4" `
     --bundle-tar $TAR --expected-bundle-sha256 $BUNDLE_SHA `
     --checkpoint "$WATCH\s2\checkpoints\s2_126m\model.pt" `
     --checkpoint-meta "$WATCH\s2\checkpoints\s2_126m\checkpoint_meta.json" `
     --s4-from-phase s2_126m --handoff-meta-out "$WATCH\s4\s4_handoff_meta.json"
   & $LAUNCH -PodName atomzero-scale126m-s4-126m -TarPath $TAR_S4 -RemoteWs $RS `
     -StartScript start_scale_protocol_s4_126m.sh -StatusScript status_scale_protocol_s4_126m.py `
     -InfoPath "$WATCH\s4\lium_up_s4_126m.json" -Ttl 18h -Budget 6.50
   if ($LASTEXITCODE -ne 0 -or -not (Test-Path "$WATCH\s4\lium_up_s4_126m.json")) {
     Remove-FailedPod 'atomzero-scale126m-s4-126m'; throw "launch failed for s4_126m"
   }
   python research/scale_protocol_watch.py --phase s4_126m `
     --pod-info "$WATCH\s4\lium_up_s4_126m.json" --out-dir "$WATCH\s4" `
     --baseline-phase s2_126m --baseline-artifacts-root "$WATCH\s2\archive\artifacts"
   ```
   (If S1 selected lr0.01, substitute `--s4-from-phase s2_126m_lr001`,
   checkpoint/meta paths under `$WATCH\s2\checkpoints\s2_126m_lr001\`,
   `start_scale_protocol_s4_126m_lr001.sh`,
   `status_scale_protocol_s4_126m_lr001.py`, `--phase s4_126m_lr001`,
   `--baseline-phase s2_126m_lr001`; baseline/checkpoint lr must match. The
   optional private-HF fallback requires HF_TOKEN and both `s2_126m*/model.pt`
   and sibling `s2_126m*/checkpoint_meta.json`; absence of the S2 checkpoint
   meta or baseline run/eval artifacts fails closed (clear NO-DATA gate
   problems: missing prior S2 baseline artifacts/root or resume sha mismatch),
   never silently continues.)
   After any run verify `lium ps --json` empty of the pod; watcher does this
   automatically and writes the receipt. No capability/ASI claim until
   separate frozen gates.

## 8. S0 verification evidence (CPU-only; no pods/GPU/corpus download)

- **Frozen branch/HEAD**: `research/scale-protocol-126m`, worktree
  `%TEMP%/opencode/scale_protocol_wt`, initial freeze commit
  `f37e129c648d5688723ae7c1ae7269b08a2c5aff`; this prereg/code includes the
  post-audit launch-blocker fixes (B1-B4 + S4 handoff/resume binding) committed
  on the same branch; docs are not in the bundle so doc-only edits do not
  change the bundle tar hash.
- **Audit blockers fixed with reproduction + regression tests (CPU-only):**
  - **B1 (launcher READY vs check_env):** `x_run_combo_pod.ps1` touches
    `$RemoteWs/READY`; old `check_env.py` failed `unpinned extra files present:
    ['READY']` before `nohup`. Fixed start scripts remove `$WS/READY` before
    `check_env.py` and `check_env.py` allows only exact `READY` (+ exact S4
    preplaced resume pair for `s4_*` phases); unknown extras still exit 2.
    Launch-flow test extracts the tar, touches `READY`, runs the start-script
    `check_env` step (pass), checks unknown `extra.txt` rejection, and PREREG
    §7 now pre-creates `$WATCH\s1..s4` parent dirs (PowerShell `Set-Content`
    does not create parents / fails non-terminating with
    `$ErrorActionPreference=Continue`), checks `Test-Path`, and documents
    `Remove-FailedPod` cleanup by exact frozen pod name when the helper exits
    non-zero (helper leaves pod running on failure).
  - **B2 (stale status state):** old `_default_status_cb` merged
    `extra["state"]="evaluating"` after `state`, so final status JSON showed
    `state="evaluating"` with `stage="complete"` and the watcher never stopped
    until TTL (destroying before archive/checkpoint). Fixed state precedence
    (filter legacy `state` from extra, write authoritative `state` last);
    lifecycle tests cover preflight -> corpus_verified -> training ->
    evaluating -> complete/failed for S2 and grouped S1 with watcher
    `validate_status_doc`/`status_is_complete` and status wrapper
    `done_marker=true`.
  - **B3 (BOM pod-info):** Windows PowerShell 5.1 helper writes UTF-8 BOM;
    `load_pod_info` raised `JSONDecodeError` and returned 1 without pod
    cleanup. Fixed `utf-8-sig` + wrapper/single-list/direct pod shapes +
    strict identity validation; BOM/no-BOM tests added; `pod_info_error` now
    best-effort removes only a unique pod matching the frozen expected pod
    name (verifies absence; ambiguous/absent warns and never touches unrelated
    pods) and records cleanup/warning in the failed receipt.
  - **B4 (missing InfoPath parent dirs):** fixed per-launch
    `New-Item -ItemType Directory -Force -Path "$WATCH\s1"` .. `"$WATCH\s4"`
    before `-InfoPath`, with `Test-Path` verification/cleanup; test asserts
    ordering/paths.
  - **S4 checkpoint handoff + resume-gate binding:** handoff is now executable:
    S2 watcher archives verified `model.pt` + `checkpoint_meta.json`; builder
    `--s4-handoff-tar` validates frozen base bundle + S2 meta/config/optimizer/
    step-19317/seen/file-SHA and produces the dynamic S4 launch tar containing
    only `checkpoints/resume/{model.pt,checkpoint_meta.json}`; `check_env`
    validates preplaced pair fail-fast; runner pod preflight validates full
    checkpoint (config/optimizer saved+live/step/seen/states/sha) before corpus
    download and refuses unbound/absent/invalid resume; existing intermediate
    S4 checkpoint requires `resume_origin.json` provenance. S4 aggregate gate
    requires prior S2 run/eval/checkpoint_meta artifacts, validates baseline
    checkpoint_meta.json, and binds `resume_validation.from_phase`,
    `start_step=19317`, `start_seen=2531917824`, `start_sha256 == S2 checkpoint
    sha256`, final sha/step/seen; missing artifacts or any mismatch returns
    explicit NO-DATA problems (never silent pass; S3 baseline rejected).
    Tests cover handoff tar deterministic build/CLI/extracted check_env,
    tamper/missing meta/invalid optimizer/live-state fail-closed, staging +
    intermediate provenance, and aggregate sha/step/missing-baseline NO-DATA.
- **Tests (CPU-only, `-p no:cacheprovider`)**: **16 passed** for
  `tests/test_scale_protocol.py` on the final code (11 prior tests retained:
  exact params 126,603,827 / 63,027,047 and formula/config/from_config;
  step/token/chunk/cosine/resume arithmetic; eval manifest/slice pins;
  sampler exclusions real 519 chunks + synthetic boundaries/parity/wrap/restart
  determinism; CPU tiny eval frozen-slice + dev-tail64 paths + fail-closed
  manifest/offset/size/hash/tokenizer/checkpoint; gate boundaries
  -0.05/-0.08 +/-1e-12 + S1 lr dev rule + NO-DATA semantics; pre-frozen
  configs/CLI flags/result validation; aggregate PASS/NO-GO/NO-DATA for
  S1/S2/S3/S4; deterministic bundle/check_env/preflight/launcher wrappers;
  seed receipt fail-closed; watcher health/identity/safe-tar checks; plus 5 new
  blocker tests for B1/B4 READY launch flow, B2 lifecycle, B3 BOM/cleanup,
  S4 handoff/resume binding, PREREG dirs/cleanup/S4 docs). No pycache/pytest
  cache left; worktree clean at final committed HEAD. Exact final package run:
  **16 passed in 150.79 s** (final code; docs not in bundle).
- **Relevant existing tests (CPU-only)**: `test_modern_muon_combo.py`,
  `test_muon_optimizer.py`, `test_modern_block.py`, `test_scale_eval.py`,
  `test_verify_6b_checkpoint.py`, `test_checkpoint_gate.py` -> **94 passed in
  25.97 s**.
- **Bundle**: `%TEMP%/opencode/scale_protocol_bundle.tar`, **556,777 bytes**,
  SHA-256 **`13b3766342db6407fcd16a6de42b0ee22d0af2718d5cc64756393a2f8a29da55`**
  (supersedes pre-audit `1562eeae...`); 67 tar members (66 pinned files +
  `pins.json`); `pins.json` SHA-256
  `77ff0255be5cfcb36a3d826f18281de41fc0bc9a4d19ee1b5e24d55d7b45fbc5`; builder
  `--verify-tar --sha-record` ok; independent deterministic rebuild to
  separate out-dir/tar produced byte-identical tar with the same SHA-256; no
  12GB corpus in bundle (`data/corpus_v6_tokens.bin` absent); pinned closure =
  10 configs + umbrella + eval manifest + copied slices manifest + seed
  receipt + 8 slice bins + 8 harness modules + 10 source files + tokenizer +
  `check_env.py` + start/status wrappers (frozen config/umbrella/source/slice/
  tokenizer/seed hashes unchanged). Build meta/SHA manifest:
  `%TEMP%/opencode/next_wave_scan_tmp/scale_protocol_build_tmp/scale_protocol_build_meta.json`
  and `.../scale_protocol_bundle_sha256.txt`.
- **Extracted check_env outside worktree**:
  `python check_env.py --bundle <extracted> --pins <extracted>/pins.json
  --skip-cuda --skip-torch --phase s1` -> exit 0, `ok=true`, pins 66/66
  (`pins_sha256=77ff0255...`), corpus remote check required at pod launch,
  local corpus not downloaded; exact `READY` launcher marker accepted (and
  start scripts remove it); unknown extra file (`extra.txt`) -> exit 2;
  tampered pinned file / tampered seed receipt -> exit 2 fail-closed; S4
  handoff tar extracted check_env -> exit 0 with validated preplaced pair,
  tampered checkpoint or non-S4 phase with resume pair -> exit 2.
- **Runner preflight outside worktree** (CPU-only, `--preflight-only
  --require-pins`, extracted bundle, no GPU/no corpus): key phases `s1`
  (both S1 lr002/lr001 configs), `s2_63m`, `s2_126m`, and `s4_126m` all exit 0
  with `ok=true`, pins 66/66, eval/slice/tokenizer/seed-scan receipt checks ok,
  exact model audit params 126,603,827 (126M) / 63,027,047 (63M) +
  config/from_config ok, trainer CLI flag acceptance + eval `--help` flags ok
  (including S4 `--resume`), tiny CPU forward/backward/Muon step ok, corpus
  `local_present=false`, `remote_check_required=true`; S4 preflight reports
  `resume_checkpoint.required_at_pod_launch=true` (missing preplaced pair is
  allowed only for CPU/S0 preflight; pod runner fails closed before corpus),
  invalid preplaced pair fails preflight closed. See build temp
  `preflight_key_summary.json` and `preflights/preflight_{s1,s2_63m,s2_126m,s4_126m}.json`.
  All 10 frozen configs + umbrella are validated by schema/tests; tampered
  config/seed receipt fails preflight closed.
- **Corpus HTTP evidence (no 12GB download)**: HEAD 200 `content-length:
  12000007500`, `accept-ranges: bytes`, ETag
  `f3e89eee66b1a21ed5b81270ba5eeb2a73fb6216ef71fc8463a5eb62c59425de`;
  Range 206 fetches of all 7 fresh slices matched every manifest SHA-256 and
  65,664 B size; E0 range `999933444-999999107` matched pinned SHA
  `a2559864...`.
- **Seed scan**: receipt pinned in schema/bundle (`7d50931a...`), 74 roots +
  git history, zero exact requested-seed hits/collisions; broader block hits
  were only planning range end 20270331 mentions in config_sweep_2_wt; JEPA
  seeds 20261251-53 and other allocations disjoint; preflight seed scan fails
  closed on tampered receipt/config.
- **S0 must not launch pods**: `pod_launched=false`, no Lium/GPU commands were
  executed; no active pods were created/touched; existing worktrees/main repo/
  JEPA pilot untouched. S1-S4 remain prepare-only pending architecture lock,
  budget authorization and Lium availability.
