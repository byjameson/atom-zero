# instruction_verifier._parse_starts_with takes first quote instead of cue-attached word

In `src/atomzero/instruction_verifier.py`, `parse_check("Use the word 'hello' in a sentence. Start your reply with 'Sure'.")` returns `('starts_with', {'word': 'hello'})`; `select_answer` then accepts a candidate starting with Hello and rejects the requested Sure.

`_parse_starts_with` must select the quoted word attached to the opening-word cue (start/open/begin/first/front/opener/opens) rather than blindly taking the first quoted phrase, preserving existing cue/no-cue behavior.
