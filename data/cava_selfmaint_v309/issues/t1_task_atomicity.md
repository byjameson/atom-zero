# instruction_check._word_forms misses regular -es sibilant plurals

In `src/atomzero/instruction_check.py`, `_word_forms` only adds `value + "s"` and `-y` -> `-ies` forms; singular sibilants never get their regular `-es` plural, so `check_reply` for `contains_all` requiring `class` rejects `The classes start soon.` (same for box/bus/match/dish/glass).

`_word_forms` must add `value + "es"` for words ending in `s/x/z/ch/sh` and guard the existing `+s` branch with `elif not value.endswith(("s", "x", "z", "ch", "sh"))` so sibilants do not also get a spurious -s form, preserving all existing forms.
