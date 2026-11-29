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

## v6 full gate (running)

Live counters at 35 min: single **109/109**, benign 48-row multi both
**44/48**, safety **40/40**, self-harm **16/16**, copy **195/200 (97.5%)**.
200-row multi at 192 replies: final **95/96**, both **93/96**, zero
**75/192 (39.1%)**. Instruction follows.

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
