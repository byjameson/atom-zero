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

## Status

- Smoke: `data/scratch_corpus_v5_smoke` — **201,661 tokens / 403,322 bytes**
  from FineWeb-Edu, 211 docs, 3 filtered.
- Full 1.5B build is running in the background:
  `data/scratch_corpus_v5/tokens.bin`
- This is a data ablation against corpus v4 at the same 300M architecture and
  token budget. Do not train on it until the v4 300M run and gate finish.
