# The name fact swallows the rest of the message

`extract_facts` in `src/atomzero/chat_human.py` reads the name with
`r"\bmy name is ([A-Za-z][\w .'-]{0,40})"`. The character class allows spaces
and dots, so the captured value runs past the name into following sentences or
clauses:

- "My name is Ali. I live in Paris." stores the name "Ali. I live in Paris";
- "my name is Ali and I like tea" stores the name "Ali and I like tea".

The polluted value is written into the fact memory. Replace the selected
`patterns = [...]` statement so the name stops at a sentence boundary or a
lowercase continuation, while a multi-word capitalized name such as
"Mary Jane Watson" is still kept and every other fact pattern is unchanged.
