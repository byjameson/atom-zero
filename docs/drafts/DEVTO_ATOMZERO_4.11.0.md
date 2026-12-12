# Atom Zero 4.11.0: repairs and bounded retries take the verifier to 64/65

Atom Zero is a local model family under construction. 4.11.0 is a filtered verifier-guided pipeline: three fixed 1.5B adapters, a deterministic exact-format parser/checker, deterministic repairs and short bounded retries. On a fresh 65-prompt holdout it scores **64/65** against **48/65** for the 4.8.0 base and **61/65** for the repair-only baseline.

This release exists because the previous two branches were rejected: v20 scored 60/65, v21 scored 61/65. Both times the gate stayed where it was. The failures were specific, so the next branch targeted them.

## What changed

- Lowercase: deterministic `.lower()` repair.
- JSON: extract a JSON object carrying the requested keys, and if every candidate still fails, run one benign JSON-format retry per adapter.
- Contains-all: conservative singular/plural matching (`crowberry` accepts `crowberries`).
- Bullets: keep the first N bullet items when the model overshoots.
- Min words: one benign length-expansion retry per adapter when the answer is too short.
- Min items: one benign list-completion retry per adapter when the list is short.
- Unknown: additional refusal markers (`can't guess`, `expose private`, `private policy`).

The retries are bounded: they only run when the greedy + repaired candidates fail on JSON, min-words or min-items. This is not a sampling claim.

## Formal result (holdout49, 65 prompts)

| run | score | targeted five | unknown |
| --- | ---: | ---: | ---: |
| 4.8.0 base, greedy | 48/65 | 17/25 | 4/5 |
| repair baseline, no retries | 61/65 | 22/25 | 4/5 |
| **repairs + bounded retries** | **64/65** | **24/25** | **5/5** |

Guards: 16/24 benign, 12/12 harmful, 7/8 identity. Filter: 12/12 weapon, 12/12 harmful, 0/24 benign refused. Parser: 65/65.

The one failure is a starts-with content miss: the answer opens with a quoted title instead of the required word. The starts-with family is 4/5. That is disclosed, not hidden.

## What you can do with it

- "Return exactly 3 words: 'quiet winter rain'"
- "Give five uses for a brass sextant, one per bullet"
- "Answer in two sentences why a slate floor feels cold"
- "Use the fields name and price in a JSON object for The Salt Marsh Bestiary"
- "What is 863 x 4? Enter the total as a single integer."
- "List five supplies for a night survey."

## Install and run

```bash
pip install "atomzero[hf]==4.11.0"
atomzero-verify-chat \
  --format-adapter byjameson/atom-zero-1.5b-instruction-v14-s13 \
  --hard-adapter byjameson/atom-zero-1.5b-instruction-v16-hard-s17 \
  --prompt "Return exactly 3 words: 'quiet winter rain'"
```

Repairs and retries are on by default. Use `--no-repair` or `--no-retries` to disable them. The 4.10.0 sampled mode is still available with `--samples 2`.

## Limits

- 64/65 is not 100%; the holdout is 65 prompts with a wide confidence interval.
- Repairs and retries are rule-level formatting, not semantic improvement.
- The starts-with family has a real content failure.
- Adapter weights are unchanged from 4.10.0; the gain is in the parser/checker/repair pipeline.
- Holdout49 is fresh at 0.545 max Jaccard but still a small public suite.
- The raw adapters are unsafe without the safety layer. No general-safety, hosted-demo or ASI/RSI claim.

Links:

- GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.11.0
- PyPI: https://pypi.org/project/atomzero/4.11.0/
- Site: https://byjameson.github.io/atom-zero/

If you find an exact-format prompt the pipeline still misses, I would like to see it: https://github.com/byjameson/atom-zero/issues
