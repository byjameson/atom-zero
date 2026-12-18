# The teacher provider stringifies whatever content it gets

`TeacherProvider.ask` in `src/atomzero/teacher_provider.py` turns the message
content into text with `str(content or "").strip()`. An OpenAI-compatible
server may return the content as a list of parts (the standard shape) or as a
malformed value: a list becomes the literal repr
`"[{'type': 'text', 'text': 'hi'}]"` and an integer becomes `"123"`, both
returned as a successful teacher answer that is stored downstream as an
unverified note.

Replace the selected `content = str(content or "").strip()` statement so a
list of text parts is joined into its text and any other non-string content
raises `TeacherProviderError`. Plain string content must be unchanged.
