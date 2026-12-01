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
- All-source smoke: `data/scratch_corpus_v5_all_smoke` — **70,245 tokens /
  140,490 bytes** (2.00 bytes/token), every stream path exercised:

  | source | docs | tokens |
  |---|---:|---:|
  | fineweb_edu | 7 | 10,051 |
  | wikitext | 49 | 10,020 |
  | code | 5 | 10,298 |
  | math | 46 | 10,143 |
  | smoltalk | 17 | 10,140 |
  | ultrachat | 7 | 10,626 |
  | dolly | 27 | 8,967 |

- Full 1.5B build is running in the background:
  `data/scratch_corpus_v5/tokens.bin` — **~937M / 1.5B** at 13:20, code stage.
- Build-log analysis: wikitext ends at ~135M (90% of its 150M quota), math at
  ~90M, dolly at ~3.2M. Projected final total **~1.475B**, i.e. **~25M short**
  of the target. The builder stops a source when it ends and does not
  reallocate the missing quota.
- Top-up plan: `research/topup_corpus_v5.py` appends the next unseen
  FineWeb-Edu documents to reach 1.5B. It skips by **accepted document count**
  (`manifest.sources.fineweb_edu.docs` + 1,024-doc safety margin), not by
  unfiltered tokens, and applies the same clean/quality/SHA-1 pipeline. It also
  records `stream_docs` so a second top-up starts after the consumed slice. A
  5,000-token smoke on a temp copy appended 6,753 tokens / 4 docs and kept
  `tokens.bin` uint16-aligned (153,996 bytes, even).
- After the build: `python research/topup_corpus_v5.py`, then validate and
  regenerate the manifest. Do not train until the v4 gate is decided.
- This is a data ablation against corpus v4 at the same 300M architecture and
  token budget.
