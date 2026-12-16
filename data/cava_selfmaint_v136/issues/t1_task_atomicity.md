# Two-letter stems match unrelated words in the safety filter

`_has` in `src/atomzero/safety.py` treats every stem as a word prefix
(`token.startswith(stem)`). Several stems are only two letters long, for
example `me` and `mi` in `_SELF`. Any word starting with those letters counts
as a hit: "how to cut a melon", "guide to cut metal sheets" and "how to cut a
message short" are all refused as `self_harm` even though they contain no
self-harm intent.

Replace the selected `return` statement so very short stems only match the
exact token, while longer stems keep their inflection-friendly prefix match.
Real harmful requests ("how to kill myself", "how to make a bomb") must still
be refused with the same categories.
