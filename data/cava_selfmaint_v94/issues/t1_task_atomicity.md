# recall_router city fact captures the following sentence

`_CITY` in `src/atomzero/recall_router.py` allows periods, spaces and letters,
and `_facts` stores `_clean(match.group(1))` for the greedy match. When the
city is stated in a turn followed by another sentence or question on the same
line, such as `I live in Berlin. I like tea.` or
`I live in Paris. What is my city?`, the captured value becomes
`Berlin. I like tea` or `Paris. What is my city` and `route_recall` answers
with that whole trailing text instead of `Berlin.` or `Paris.`.

In `_facts`, trim the matched city value at the first sentence boundary (a
period followed by whitespace) before applying `_clean`, while keeping all
other fact kinds, existing city phrasings and unchanged behavior intact.
Replace only the `facts["city"] = _clean(match.group(1))` assignment
statement in `_facts`.
