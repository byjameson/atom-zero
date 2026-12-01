# Corpus v4 held-out baseline

Date: 2026-12-01

The corpus-v4 300M run initializes from the 300M pilot checkpoint
(`dist/vastai/manual/atom-zero-300m-pilot/model.pt`, 1,146,570,842 bytes).
Before the run finishes, the init was evaluated on the **corpus-v4** held-out
split so the final checkpoint has a same-split reference.

## Command

```powershell
python research/eval_pretrain.py `
  --checkpoint dist/vastai/manual/atom-zero-300m-pilot `
  --corpus data/scratch_corpus_v4/tokens.bin `
  --tokenizer checkpoints/atom-zero-150m-crisis-topup-v1/chat_en_bpe8k.json `
  --windows 64 --device cuda `
  --out research/results/eval_v4_init.json
```

## Result

| checkpoint | loss | ppl | bpb | params | windows |
|---|---:|---:|---:|---:|---:|
| 300M pilot init on corpus-v4 split | **1.0929** | **2.983** | **0.9952** | 286,627,840 | 64 |

`research/results/eval_v4_init.json` records 32,768 scored tokens (64 x 512)
and 51,917 scored bytes.

This is the reference for `scripts/vastai/finalize_v4.py`; the final v4
checkpoint must beat **loss 1.0929** on the identical split. A raw-loss win is
necessary but not sufficient: the SFT/behavior gate still decides 3.8.0.
