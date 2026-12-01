# Corpus v6: 300M at Chinchilla-optimal tokens

Started: 2026-12-01

Status 2026-12-01: **complete**. `tokens.bin` is **12,000,007,500 bytes =
6,000,003,750 tokens**; EOF = VDL = path size; manifest consistent; tail
sample 0 invalid tokens; `validate_corpus.py` 0 failures. HF upload is pending
until after the v4 checkpoint download so it does not compete for bandwidth.

The v4/v5 corpora are 1.5B tokens for a 286.6M model = **5.2 tokens/param**,
well below the compute-optimal ~20. Corpus v6 scales the natural-text-first
recipe to **6B tokens**, so the same 300M architecture gets ~21 tokens/param.
This is the highest expected capability gain per dollar before changing model
size.

## Mix

| source | quota | share (planned) |
|---|---:|---:|
| FineWeb-Edu | 3,770,000,000 | 62.8% |
| code (codeparrot-clean) | 1,200,000,000 | 20.0% |
| smoltalk | 500,000,000 | 8.3% |
| ultrachat | 300,000,000 | 5.0% |
| wikitext-103 | 150,000,000 | 2.5% |
| MetaMathQA | 100,000,000 | 1.7% |
| dolly | 5,000,000 | 0.1% |
| **total** | **6,025,000,000** | |

Wikitext/math/dolly will exhaust before their quotas (~25M short), so the real
total is expected around **6.0B**; any shortfall is topped up from the next
FineWeb-Edu slice with `research/topup_corpus_v5.py` (same filters, doc-count
skip).

Natural text stays ~65%, code 20%, synthetic dialogue ~13%. That is more code
than v5 (16.7%) but still far from v4's 33.8%.

## Build

```powershell
python research/make_corpus_v5.py `
  --target-tokens 6000000000 `
  --out data/scratch_corpus_v6 `
  --quotas "fineweb_edu=3770000000,wikitext=150000000,code=1200000000,math=100000000,smoltalk=500000000,ultrachat=300000000,dolly=5000000"
```

- output: `data/scratch_corpus_v6/tokens.bin` (~12 GB uint16)
- same filters as v5: min 200 chars, ASCII >= 0.90, unique-word >= 0.25,
  URL cap, exact SHA-1 dedup
- expected wall time: ~5-7 h on the host, while v4 trains on Vast

### Post-build automation

`scripts/vastai/finalize_corpus_v6.py --execute` is already running. It:

1. waits for the build manifest and a stable `tokens.bin`,
2. tops up to 6.0B from the next FineWeb-Edu slice if short,
3. runs `validate_corpus.py`,
4. computes SHA-256 and writes it into the manifest,
5. creates private `byjameson/atom-zero-corpus-v6` and uploads
   `tokens.bin` + `manifest.json`,
6. verifies remote file sizes and writes
   `research/results/corpus_v6_finalize.json`.

It does not rent a GPU or start training.

## Training plan

- 183,105 steps x 32,768 tokens = **5,999,984,640 tokens**
- same 300M config: dim 1,280, 14 layers, 16 heads, FF 5,120, 512 context
- init from `byjameson/atom-zero-300m-pretrain` (same pilot init as v4/v5)
- A100 SXM4 40GB at ~41k tok/s: **~40.6 h**, **~$27.5** at $0.677/h
- upload corpus to private `byjameson/atom-zero-corpus-v6` before renting;
  fetch from HF on the instance
- no second Vast instance while v4 is running
- launch only after the v4 gate and v5 ablation show the data recipe is sound

```powershell
python scripts/vastai/launch_pretrain.py `
  --offer-id <fresh-id> --dph <fresh-dph> `
  --corpus data/scratch_corpus_v6/tokens.bin `
  --hf-corpus-repo byjameson/atom-zero-corpus-v6 `
  --hf-init-repo byjameson/atom-zero-300m-pretrain `
  --run-name atom-zero-300m-v6 --steps 183105 `
  --batch 8 --grad-accum 8 --lr 1e-4 `
  --max-hours 44 --disk 80 --execute
```

Budget: at $0.677/h, 44 h = **$29.8**. Training is **deferred until sponsor
credit**; the current credit is reserved for v4 and host-side SFT/routing work.
The corpus build and HF upload are free; only validation/upload will run after
the v4 checkpoint download so they do not slow the paid instance.

## Decision after v6

- Compare on the common WikiText-103 eval and the full behavior gate.
- A 6B-token 300M should clearly beat v4/v5 if the data recipe is right.
- If it plateaus, the next step is 600M @ 12B (~$110) or 1B @ 20B (~$300), not
  3B+ from scratch.
