# instruction_verifier._word_limits nearest cue attribution

In `src/atomzero/instruction_verifier.py`, `_word_limits()` accepts a min cue or max cue anywhere in a wide +/-90-character window around an "N words" match and checks min before max. A distant "at least" cue therefore turns a nearby "at most 10 words" maximum into `min_words=10`, and prompts containing both limits lose the maximum or both bounds. The cue nearest to each "N words" phrase must decide its role.

Compute the nearest min/max cue distance to each `N words` match and let the closer cue decide, preserving the maximum-frame tail rule.
