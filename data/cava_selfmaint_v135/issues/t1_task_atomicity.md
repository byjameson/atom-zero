# sentences counts decimals and URLs as sentence ends

`sentences` in `src/atomzero/instruction_check.py` splits on every run of
`.`, `!` or `?` with `SENTENCE_RE = re.compile(r"[.!?]+")`. A decimal number
("3.14"), a domain ("example.com") or an abbreviation therefore creates an
extra sentence: "It costs 3.14 dollars." counts as 2. The `one_sentence` rule
then rejects a perfectly valid one-sentence answer ("It costs 3.14 dollars."
returns `(False, 'words=5')`).

Replace the selected `return` statement so a punctuation mark only ends a
sentence when it is followed by whitespace or the end of the text. Real
sentence boundaries must keep counting as before and empty fragments must
still be filtered out.
