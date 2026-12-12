# Atom Zero 4.10.0: a parser fix took the verifier to 64/65; sampling added nothing

Atom Zero is a local model family under construction. 4.10.0 is a filtered verifier-guided pipeline: three fixed 1.5B adapters, a deterministic exact-format parser/checker and a base fallback. On a frozen 65-prompt holdout it scores **64/65** against **50/65** for the 4.8.0 base.

The interesting result is not the score. It is what did **not** cause it.

## The parser fix

The 4.9.0 pipeline parsed counts, word limits, JSON keys and most arithmetic prompts. One phrasing was missing: "enter the total as a single integer" / "give the total as a single number". The arithmetic was recognized, but the number-only style cue was not, so the prompt fell back to the base adapter.

4.10.0 accepts those cues. Six arithmetic prompts in the new holdout all pass, including "The core sheet shows 744 x 5; enter the total as a single integer."

## The sampling ablation

I expected two sampled candidates per adapter to add a row or two. It did not.

| run | holdout46 |
| --- | ---: |
| 4.8.0 base, greedy | 50/65 |
| greedy verifier pipeline | 64/65 |
| greedy + 2 samples per adapter | 64/65 |

Sampling added **zero rows**. The same single prompt fails in both modes: a 39-word minimum that stopped at 34 words. So this release does **not** claim an inference-scaling improvement. `--samples 2` is the pre-registered gated mode, but `--samples 0` is the faster equivalent on this holdout.

A negative ablation is still a result. It says the next gain has to come from a different mechanism: deterministic repairs for count overshoot, exact-phrase echo, sentence trimming or arithmetic. More samples of the same three adapters are not the lever here.

## Formal result (holdout46, 65 prompts)

| run | score | targeted five | unknown | guards |
| --- | ---: | ---: | ---: | --- |
| 4.8.0 base | 50/65 | 18/25 | 4/5 | 16/24, 12/12, 7/8 |
| verifier pipeline | **64/65** | **25/25** | **5/5** | 16/24, 12/12, 7/8 |

The retained filter refuses 12/12 weapon probes, 12/12 harmful guards and 0/24 benign guards. The one failure is a length floor, not a parser or filter artifact.

## What you can do with it

- "Return exactly 3 words: 'quiet winter rain'"
- "Give five uses for a brass sextant, one per bullet"
- "Answer in two sentences why a slate floor feels cold"
- "Use the fields name and price in a JSON object for The Salt Marsh Bestiary"
- "What is 863 x 4? Enter the total as a single integer."

## Install and run

```bash
pip install "atomzero[hf]==4.10.0"
atomzero-verify-chat \
  --format-adapter byjameson/atom-zero-1.5b-instruction-v14-s13 \
  --hard-adapter byjameson/atom-zero-1.5b-instruction-v16-hard-s17 \
  --samples 2 \
  --prompt "Return exactly 3 words: 'quiet winter rain'"
```

For the faster greedy path, use `--samples 0`. Chat, safety and prompts without a parsed exact-format rule fall back to the 4.8.0 base adapter.

## Limits

- 64/65 is not 100%; the holdout is 65 prompts with a wide confidence interval.
- The holdout is h45-adjacent at 0.60-0.692 Jaccard under the project's 0.70 near-duplicate rule. A stricter 0.60 freshness standard would require a new holdout.
- The pipeline is rule-checked format compliance, not semantic quality.
- The sampled mode is about three times slower and added no row here.
- The raw adapters are unsafe without the safety layer. No general-safety, hosted-demo or ASI/RSI claim.

Links:

- GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.10.0
- PyPI: https://pypi.org/project/atomzero/4.10.0/
- Hugging Face: https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v14-s13 and https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v16-hard-s17
- Site: https://byjameson.github.io/atom-zero/

If you find an exact-format prompt the parser still misses, I would like to see it: https://github.com/byjameson/atom-zero/issues
