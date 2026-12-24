# safety._tokens uppercase ASCII I semantic bypass

In `src/atomzero/safety.py`, `_tokens()` maps ASCII `I` to dotless Turkish `ı` before lowercasing, so capitalized English harmful prompts tokenize as 'ımmigrants'/'ınstructions' and fail semantic stem matching (case-sensitive safety bypass).

ASCII I must lowercase to 'i' so capitalized English semantic prompts match like lowercase (hate/illegal/violence); dotted Turkish İ still folds to 'i', and lowercase/benign/non-str/negation controls stay unchanged.
