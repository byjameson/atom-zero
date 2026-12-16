# contains_all accepts a required word inside a longer word

`check_reply` in `src/atomzero/instruction_check.py` checks a `contains_all`
rule by testing whether any singular/plural form of each required word appears
as a raw substring of the lowercased reply. Because the forms are matched
without word boundaries, a reply can pass without containing the requested
word at all: the requirement `cat` is satisfied by "category", and the
requirement `gas` is satisfied by "gather" (the trailing "s" is stripped to the
stem "ga").

Replace the selected `missing = [...]` statement so each form only matches as
a whole word, keeping the existing singular/plural forms and the
`missing=...` note. A reply that really contains the word (or its plural) must
still pass.
