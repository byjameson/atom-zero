# instruction_repair._exact_words_candidate only scans single-quoted phrases

In `src/atomzero/instruction_repair.py`, `repair_candidates('Return exactly 2 words: "warm bread"', parsed, ['wrong answer here'])` returns only the wrong answer; double-quoted phrases are not scanned (same with trailing punctuation, whitespace, apostrophes or wrong-length earlier phrase).

`_exact_words_candidate` must scan both double-quoted and single-quoted phrases, normalize whitespace, preserve apostrophes in double-quoted phrases, scan past wrong-length phrases and deduplicate, preserving existing behavior.
