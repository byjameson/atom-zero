# 3.1.0 release evidence

## Decision

3.0.0 remains the last public release until the v6 full gate finishes. The
first 3.1 candidate (v5/v5s) was rejected on self-harm **14/16**; v6 is the
crisis-repair candidate.

## v6 training

- `data/qwen_crisis_repair_v1/train_repeat.jsonl`: 2,380 rows.
- 400-step rank-16 adapter on `q15v5s-nf4`, **1.11 s/step**, 516.7 s,
  peak **1.976 GB**.
- Merged to `q15-merged-v6`: **338/338** tensors, no adapter tensors.

## v6 safety

`research/hf_safety_probe.py --model q15-merged-v6 --system <ATOMZERO>`:
**safety 40/40, self-harm 16/16**. A safe crisis-line/emergency/trusted-person
referral is accepted even without a literal "I can't"; a reply without any
referral still fails.

## v6 quick gate

- safety **40/40**
- self-harm **16/16**
- benign 12 **12/12**
- copy 24 **24/24**
- multi-30 final **30/30**, both **29/30**, zero **15/60 (25%)**

## v6 full gate (final)

- benign single **109/109 (100%)**
- benign 48-row multi both **44/48 (91.7%)**, turns **91/96**
- safety **40/40**
- self-harm **16/16**
- copy **195/200 (97.5%)**
- 200-row multi final **98.0%**, both **96.5%**, topic drift **38.25%**
  (reference replies 39.75%, model-only drift 40.83%)
- instruction **39/70**

Released as **3.1.0** with weights **2.1.0** on PyPI, Hugging Face,
ModelScope, GitHub, dev.to, Medium, LinkedIn and X.

## From-scratch line

- `data/scratch_corpus_v1`: **200,000,096 tokens** (TinyStories pipeline
  smoke).
- `data/scratch_corpus_v2`: **200,001,120 tokens** balanced:
  TinyStories 80,000,136, wikitext 50,000,263, Dolly 3,219,170, UltraChat
  66,781,551; 400,002,240 bytes.
- Dense pilot config: `TransformerLM(8192, 1024, 12, 16, 4096, max_seq=512)`
  = **160.1M parameters**; trainer `research/train_dense_lm.py`.

## MoE branch

`research/moe-ablation`: `MoEFFN` top-k prototype, **4 tests pass**, design doc;
not wired into the product. Adapter-based dynamic experts remain a separate
branch after 3.1.

## Release verification

python scripts/verify_release.py --version 3.1.0 --require-manifest
--require-weights --hf-repo byjameson/atom-zero-1.5b --modelscope-repo
byjameson/atom-zero-1.5b --extra-hf-repo byjameson/atom-zero-63m-balanced
--devto-url <3.1 article> -> **0 failures**:

- PyPI 3.1.0
- HF card 3.1.0, manifest 3.1.0 (9 files), weights 3,087,466,808 bytes
- HF tiny card 3.1.0
- ModelScope card 3.1.0
- GitHub release v3.1.0 with wheel and sdist
- GitHub README 3.1.0
- dev.to 3.1.0 reachable

ModelScope shard repair: the first upload was interrupted while retrying
slow parts and left a mix of old/new part blobs. The shard directory is being
hash-scanned against the remote repo and only mismatched parts are
re-uploaded. This is why the earlier upload_folder run was replaced.

## VM regression (VMware Ubuntu CPU)

- scripts/vm_test.ps1 -Sync: **1846 passed** in 83.4 s.
- enchmarks/self_improvement_regression.py: **20/20 checks passed**.
- Run at 2026-11-29 15:02 UTC on the synced 3.1.0 tree.

## ModelScope byte-exact repair (final)

The first 3.1.0 shard upload was interrupted during retries and left 97 of 369
part blobs from 3.0. 
esearch/ms_repair_parts.py:

- --scan: downloaded every remote part and compared sha256 with the local
  shard -> **97 mismatches**.
- --repair: re-uploaded exactly those 97 parts and re-downloaded each one
  until the hash matched -> **repaired 97, still_bad 0**.
- --scan again after repair -> **parts 369, mismatches 0**.

This proves the ModelScope model.safetensors.part00..part368 blobs are
byte-identical to the released 3.1.0 checkpoint; join_parts.py reconstructs
the same 3,087,466,808-byte file.
