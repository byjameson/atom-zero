# instruction_repair._sentence_count decimals/URLs

In `src/atomzero/instruction_repair.py`, `_sentence_count()` splits on every `[.!?]+` run, unlike the checker's sentence-boundary rule. Decimals (`3.14`) and URLs (`example.com.`) overcount sentences and trigger spurious repairs for answers that already satisfy the rule.

`_sentence_count()` must treat punctuation inside decimals/URLs as non-boundaries so counts match sentence-check behavior and already-valid candidates are not repaired; closing-quote truncation, standard sentence truncation, empty input and existing controls stay unchanged.
