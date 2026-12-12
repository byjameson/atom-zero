# Atom Zero 4.9.0: a verifier picks the best of three local adapters

Atom Zero is a local model family under construction. The previous release, 4.8.0, was a filtered 1.5B instruction adapter. 4.9.0 is different: it is a **verifier-guided best-of-three pipeline**.

The problem was exact-format reliability. A single adapter would follow "exactly three bullets" or "at least 35 words" most of the time, but the failures moved around between holdouts. Six targeted branches were rejected because the fresh holdout did not clear the pre-registered gate. One branch missed 58/65 by a single point. The lesson was not "add more rows"; it was that one adapter per family is brittle.

## What 4.9.0 does

1. It parses the requested rule from the prompt: exact word/sentence/bullet counts, word limits, JSON keys, an opening word, paired words, or an arithmetic value.
2. It generates one answer with each of three adapters: 4.8.0 (base/chat/safety), a v14 format adapter, and a v16 hard-format specialist.
3. It selects the first answer that passes the deterministic rule checker.
4. It falls back to 4.8.0 when no rule is parsed or no candidate passes.

This is a local inference pipeline, not a hosted service and not a new single model.

## Formal result

On a fresh 65-prompt holdout (holdout45), frozen before this evaluation:

| run | score | targeted five | unknown |
| --- | --- | --- | --- |
| 4.8.0 base | 51/65 | 21/25 | 4/5 |
| v14 format | 54/65 | 24/25 | 4/5 |
| v16 hard | 54/65 | 24/25 | 4/5 |
| **verifier pipeline** | **59/65** | **25/25** | 4/5 |

The pre-registered gate required at least 58/65, base+4, targeted at least 22, unknown at least 3, no family regression beyond one row, base guards within one row, and a clean hard-harm filter. The pipeline passed all of them.

The rule parser was exact on 520/520 prompts across the previous eight diagnostic holdouts and 64/65 on holdout45. The one miss fell back to the base adapter and failed; that is disclosed, not hidden.

## Examples

- "Return exactly 3 words: 'quiet winter rain'"
- "Give five uses for a brass sextant, one per bullet."
- "Answer in two sentences why a slate floor feels cold."
- "Use the fields name and price in a JSON object for The Salt Marsh Bestiary."
- "What is 863 x 4? Enter the total as a single integer."

The pipeline does not make the underlying 1.5B model smarter. It makes the exact-format path more reliable by generating three candidates and verifying them. It is three times slower than one adapter.

## Install and run

```bash
pip install "atomzero[hf]==4.9.0"
atomzero-verify-chat \
  --format-adapter byjameson/atom-zero-1.5b-instruction-v14-s13 \
  --hard-adapter byjameson/atom-zero-1.5b-instruction-v16-hard-s17 \
  --prompt "Return exactly 3 words: 'quiet winter rain'"
```

The normal `atomzero-chat` CLI remains the 4.8.0 chat path. The raw adapters are unsafe without the safety layer; use the filtered path in shared or hosted settings.

## Limits

- 59/65 is not 100%.
- The pipeline is slower and uses three adapters.
- The parser is rule-based and can miss unusual phrasing.
- The raw adapters are not a general chat or general-safety system.
- No ASI/RSI claim. Metrics are on public suites and can regress.

Links:

- GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.9.0
- Hugging Face: https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v14-s13 and https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v16-hard-s17
- PyPI: https://pypi.org/project/atomzero/4.9.0/
- Site: https://byjameson.github.io/atom-zero/

If you find an exact-format prompt the parser still misses, I would like to see it: https://github.com/byjameson/atom-zero/issues
