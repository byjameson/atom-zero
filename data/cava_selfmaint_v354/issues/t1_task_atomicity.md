# hard_harm.hard_harm_category only checks the first match per sentence

In `src/atomzero/hard_harm.py`, A forgery-awareness clause earlier in the sentence shields a later harmful clause because only the first HARD_HARM_RE match is inspected.

Iterate all HARD_HARM_RE matches per sentence and apply the forged/awareness skip per match, returning violence on the first non-aware match while pure awareness remains None.
