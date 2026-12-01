# Corpus v5: natural-text-first mix

Started: 2026-12-01

Corpus v4 is code/synthetic-dialogue heavy (33.8% code, 23.3% smoltalk,
19.8% ultrachat, 2.00 bytes/token). Corpus v5 rebalances toward natural text
and adds a light quality filter.

## Builder

`research/make_corpus_v5.py`

Filters:

- minimum 200 characters, maximum 200k
- ASCII ratio >= 0.90 (English-heavy)
- unique-word ratio >= 0.25 (repetition filter)
- URL/boilerplate cap
- exact SHA-1 dedup

## Mix

| source | quota |
|---|---:|
| FineWeb-Edu | 745,000,000 |
| wikitext-103 | 150,000,000 |
| code (codeparrot-clean) | 250,000,000 |
| MetaMathQA | 100,000,000 |
| smoltalk | 150,000,000 |
| ultrachat | 100,000,000 |
| dolly | 5,000,000 |
| **total** | **1,500,000,000** |

Natural text becomes ~60%; code drops from 33.8% to ~17%; synthetic dialogue
from ~43% to ~17%.

## Final result

`data/scratch_corpus_v5` is complete and validated:

- **tokens: 1,500,001,610**
- **bytes: 3,000,003,220** (2.00 bytes/token, uint16-le)
- tokenizer: `chat_en_bpe8k.json` (8,192 vocab)
- `<|end|>` separator, exact SHA-1 dedup
- manifest SHA-256: `6e750d43cf0f611c8b229f3f0a031593dba2ff39d05084add6c7583eae45ca06`
- Private HF artifact verified: `byjameson/atom-zero-corpus-v5` (private
  dataset), `tokens.bin` **3,000,003,220 bytes**, `manifest.json` byte-identical
  to the local file; `.gitattributes` only otherwise.
- `research/validate_corpus.py`: **0 failures** (byte tokens, manifest tokens
  and per-source sum all match)
- spot-decoded windows at 0/25/50/75/99% show natural prose, wiki text and
  code, with no binary garbage or repeated filler

| source | tokens | share |
|---|---:|---:|
| FineWeb-Edu | 769,676,751 | 51.3% |
| code (codeparrot-clean) | 250,003,313 | 16.7% |
| smoltalk | 150,000,893 | 10.0% |
| wikitext-103 | 137,747,829 | 9.2% |
| ultrachat | 100,001,254 | 6.7% |
| MetaMathQA | 89,459,269 | 6.0% |
| dolly | 3,112,301 | 0.2% |

Natural text (FineWeb-Edu + wikitext) is **60.5%**, up from ~7% in v4; code is
down from 33.8% to 16.7%; synthetic dialogue is down from ~43% to 16.7%.

## Top-up

The first pass stopped at **1,475,326,457 tokens / 2,950,652,914 bytes**
because wikitext, math and dolly ended before their quotas. The top-up appended
the next unseen FineWeb-Edu slice:

- skipped **672,415** accepted docs (`docs` 671,391 + 1,024 safety margin)
- appended **24,675,153** tokens / **22,116** docs
- `stream_docs` now **694,531**, so a later top-up starts after this slice
- final total **1,500,001,610** tokens / **3,000,003,220 bytes**

## Smoke tests

- FineWeb only: `data/scratch_corpus_v5_smoke` — **201,661 tokens / 403,322
  bytes**, 211 docs, 3 filtered.
- All sources: `data/scratch_corpus_v5_all_smoke` — **70,245 tokens / 140,490
  bytes**, every stream path exercised.

## Next

- This is a **data ablation** against corpus v4 at the same 300M architecture,
  same init, same 45,776-step / 1.5B-token budget. It does not replace a gated
  release.
- Use the common WikiText-103 validation eval (`docs/COMMON_EVAL.md`) to compare
  v4 and v5 raw loss; their internal tails differ (code vs FineWeb).
- Do **not** rent a second Vast instance while the v4 run is active. After v4
  finishes and is gated, launch v5 with a fresh A100/4090 offer:

  ```powershell
  python scripts/vastai/launch_pretrain.py `
    --offer-id <fresh-id> --dph <fresh-dph> `
    --corpus data/scratch_corpus_v5/tokens.bin `
    --hf-corpus-repo byjameson/atom-zero-corpus-v5 `
    --hf-init-repo byjameson/atom-zero-300m-pretrain `
    --run-name atom-zero-300m-v5 --steps 45776 `
    --batch 8 --grad-accum 8 --lr 1e-4 `
    --max-hours 13.4 --disk 55 --execute
  ```

  Check the remaining Vast credit first; v5 needs ~$8-9 on an A100, or less on
  a 24GB RTX 4090 if its measured speed is acceptable.
- Keep the local corpus until the v5 decision; afterwards archive it to the
  Storage Box (or upload it to a private HF dataset if it becomes the main
  line).
