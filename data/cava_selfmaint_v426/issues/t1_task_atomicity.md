# instruction_verifier one-sentence numeric form

In `src/atomzero/instruction_verifier.py`, `_parse_one_sentence()` only matches word forms `one sentence`/`single sentence`, so numeric prompts such as `Answer in 1 sentence.` or `Write 1-sentence summary.` return None.

Numeric `1 sentence`/`1-sentence` forms must parse as `one_sentence` with `max_words=35, single_line=True`; existing word forms, 2+/plural sentence counts, 21 sentences, empty/unrelated prompts stay unchanged.
