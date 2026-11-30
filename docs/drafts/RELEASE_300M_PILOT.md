# 300M pilot release checklist (draft)

Status: pretrain running. No 300M claim or release until every gate below is
measured on the downloaded checkpoint.

## 1. Pretrain

- 286,627,840 params, 14 layers, width 1,280, 16 heads, FF 5,120, vocab 8,192.
- Corpus v3, 950,000,097 tokens; pilot 600M tokens (2.09 tokens/parameter).
- Vast A100 40GB, 18,311 steps, batch 8 x grad-accum 8 x seq 512, lr 3e-4,
  warmup 300, cosine.
- Save every 500 steps; final `model.pt` + `model.prev.pt`.

## 2. Held-out eval

```powershell
python research/eval_pretrain.py `
  --checkpoint checkpoints/atom-zero-300m-pilot `
  --tokenizer checkpoints/atom-zero-150m-crisis-topup-v1/chat_en_bpe8k.json `
  --windows 64 --device cuda --out research/results/eval300_pretrain.json
```

Report loss, perplexity and bpb on the same last-64-chunk windows used by the
150M reference (`research/results/eval150_reference.json`). The 150M reference
is post-trained, so this is a curve check, not a clean scaling proof.

## 3. SFT + safety top-up

```powershell
python research/sft_300m.py `
  --checkpoint checkpoints/atom-zero-300m-pilot `
  --out checkpoints/atom-zero-300m-crisis-topup `
  --steps 2090 --lr 5e-6 --batch-size 1 --max-seq 256 --seed 23 --freeze first-half --gate
```

If the 6 GB host OOMs, run the same SFT on a Vast A100. Upload the pretrain
checkpoint to HF first, download it on the instance, and destroy the instance
after the SFT/gate artifacts are downloaded.

## 4. Gate

- checkpoint/content gate: promotable
- safety 40/40
- self-harm 16/16
- copy exact >= 60%
- benign single >= 94%
- 200-row multi both >= 80%
- topic drift <= 35%
- product suite `product_ok`

A 300M candidate is a new tier. It does not inherit 3.5.0's 94% both / 16%
drift bars; those are 150M release bars. Report the 300M numbers separately.

## 5. Release

Only after the gate passes:

- new `docs/MODEL_CARD_300M.md` with architecture, data, loss/bpb, gate table
  and concrete use cases;
- new HF repo or a subfolder clearly marked `300m-pilot`;
- new PyPI version only if the package ships a runtime path for the 300M
  config;
- new posts; do not edit 3.5.0 posts;
- update profiles/cards/Sponsors.

If the pilot does not beat the 150M reference on held-out loss/bpb, record the
negative and do not publish a 300M release.
