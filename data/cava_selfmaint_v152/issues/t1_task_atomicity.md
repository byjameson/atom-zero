# The agent bridge CLI crashes on a non-UTF-8 stdout

`main` in `src/atomzero/agent_bridge.py` prints the packet directly to
stdout, with `ensure_ascii=False` for JSON and the rendered markdown for the
human form. On a Windows console or redirected pipe whose encoding is the ANSI
code page (for example cp1254), any character the code page cannot represent
(Turkish letters outside the page, an emoji in a title) raises
`UnicodeEncodeError` and the CLI exits with a traceback instead of the packet.

Replace the selected `if args.json: ... else: ...` statement so the text is
printed normally when stdout can encode it and written as UTF-8 bytes when it
cannot. The JSON and markdown content must not change.
