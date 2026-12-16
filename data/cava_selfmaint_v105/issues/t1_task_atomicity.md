# format_router treats a longer word sharing the opener prefix as the opener

`_with_opener` in `src/atomzero/format_router.py` decides whether a required
opening word is already present with `text.lower().startswith(word.lower())`.
That is a prefix test, not a word test: for a prompt such as
`Start your reply with 'Sure' and name a boat.` a reply beginning `Surely ...`
is returned unchanged, so the requested opener is never added. The same
failure occurs for opener `No` and a reply beginning `Nobody ...`.

Replace the `if text.lower().startswith(word.lower()):` / `return text` early
return in `_with_opener` with a whole-word prefix check: the opener counts as
present only when it matches at the start and is not followed by a word
character (for example `re.match(rf"{re.escape(word)}(?![\w'])", text,
re.IGNORECASE)`). Keep the unchanged return on a real match, including a match
followed by punctuation, and keep the existing prepend path for a missing
opener.
