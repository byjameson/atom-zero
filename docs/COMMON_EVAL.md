# Common held-out eval for the v4/v5 ablation

Date: 2026-12-01

The v4 and v5 corpora have different tail sources (v4 ends with a code top-up,
v5 with a FineWeb-Edu top-up), so their internal last-64-chunk losses are not
comparable. Both models are therefore also scored on a common set that neither
training corpus contains: **WikiText-103 validation**.

## Build

`research/build_common_eval.py`:

- source: `Salesforce/wikitext`, `wikitext-103-raw-v1`, split `validation`
- tokenizer: `chat_en_bpe8k.json` (8,192 vocab)
- `<|end|>` separator, uint16-le
- **303,328 tokens / 606,656 bytes**, 1,647 docs
- SHA-256: `8ae5b6cca536980b5e3f530d00766a272812770022ff8025a8f9f8f1978e0278`
- output: `data/eval_common/wikitext103_val.bin`

## Pilot baseline

```powershell
python research/eval_pretrain.py `
  --checkpoint dist/vastai/manual/atom-zero-300m-pilot `
  --corpus data/eval_common/wikitext103_val.bin `
  --tokenizer checkpoints/atom-zero-150m-crisis-topup-v1/chat_en_bpe8k.json `
  --windows 64 --device cuda `
  --out research/results/eval_common_init.json
```

| checkpoint | loss | ppl | bpb | windows |
|---|---:|---:|---:|---:|
| 300M pilot init | **3.0782** | 21.72 | **1.2315** | 64 |

## finalize_v4 smoke

`scripts/vastai/finalize_v4.py` was run end-to-end against the pilot checkpoint
(not the v4 run), with both evals enabled:

- stripped fp16 checkpoint: **594,267,967 bytes**
- v4-tail loss **1.092931** (baseline 1.092931)
- common-set loss **3.078171** (baseline 3.078171)
- exit code **1** because the pilot ties its own baseline; a real v4 checkpoint
  must go below it. The fp16 round-trip moves loss by ~1e-6.

This validates stripping, both corpora and both output files before the real
checkpoint lands.

## Use

After v4 finishes, run the same command against
`checkpoints/atom-zero-300m-v4` and `checkpoints/atom-zero-300m-v5` (when it
exists). Lower loss on this set is the only raw-text comparison that is fair
between the two corpora. It is still not a release gate: safety/copy/multi/drift
decide that.

## Do not compare internal tails

The pilot already illustrates the trap: on the **v4 tail** (code top-up) it
scores loss **1.0929**, but on the **v5 tail** (FineWeb top-up) it scores
**3.4500**. After each model trains on its own corpus, those tails are in-domain
and the numbers look good for a trivial reason. Use only this common set for
cross-corpus claims; use each corpus's tail only for monitoring its own run.
