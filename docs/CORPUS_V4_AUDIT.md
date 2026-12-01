# Corpus v4 audit: is the data bad?

Short answer: **not garbage, but imbalanced and too narrow for a general
assistant.** The 1.5B-token corpus is dominated by code and synthetic
dialogue, with little natural reference prose.

## Composition (manifest)

| source | tokens | share | docs | tokens/doc |
|---|---:|---:|---:|---:|
| code (codeparrot-clean) | 507,707,213 | 33.8% | 99,631 | 5,096 |
| smoltalk | 350,000,003 | 23.3% | 343,925 | 1,018 |
| ultrachat | 296,686,163 | 19.8% | 207,865 | 1,427 |
| tiny_stories | 150,000,037 | 10.0% | 624,276 | 240 |
| wikitext-103 | 100,000,034 | 6.7% | 580,854 | 172 |
| MetaMathQA | 92,342,729 | 6.2% | 385,860 | 239 |
| dolly | 3,287,788 | 0.2% | 14,994 | 219 |

- **77% code + synthetic dialogue**; natural reference prose is only 6.7%
  wikitext plus 10% TinyStories.
- Math stopped at 92.3M / 150M because MetaMathQA was exhausted; ultrachat
  stopped at 296.7M / 350M. The 107.7M top-up is **more code**.
- Exact SHA-1 dedup only; there is no near-duplicate pass, no quality
  classifier, no language ID and no toxicity/boilerplate filter.
- **2.00 bytes/token** across 3.0 GB / 1.5B tokens. English text is usually
  closer to 4 bytes/token, so the 8k tokenizer is spending many tokens on
  code/markup/short chat turns. Effective semantic tokens per step are lower
  than the raw count suggests.

## What this can explain

- Strong code-shaped and copy-shaped behavior, weaker general knowledge,
  identity and long-form prose.
- The 300M pilot's low copy score and multi-turn gaps are not only capacity;
  the data mix is a plausible contributor.
- The model is also undertrained relative to compute-optimal: 1.5B tokens is
  ~5.2 tokens/parameter, still far below the 20 tokens/parameter rule of
  thumb.

## What to change for corpus v5

1. Add high-quality natural text (FineWeb-Edu / books / reference) so
   reference prose is at least 30-40% of tokens.
2. Cap code at ~20% and synthetic dialogue at ~20%; add more verified math and
   reasoning.
3. Add near-duplicate MinHash, language ID, repetition, boilerplate, toxicity
   and code-syntax filters.
4. Consider a 16k/32k vocabulary; the current 8k tokenizer is inefficient on
   code and mixed text.
5. Keep a clean held-out set that is not from any training source.

The current 1.5B run is still worth doing as a **data ablation**: if held-out
loss and the behavior gate improve over 3.7.0, the mix is usable; if not, v5
starts from this audit rather than another copy-SFT loop.
