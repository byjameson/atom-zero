# copy_tool._bracket_blocks treats `[` inside a quoted value as a bracket block

`_bracket_blocks` in `src/atomzero/copy_tool.py` scans every `[` in the input
without tracking quote state outside a bracket block. When a pair is written
directly, without a surrounding `[...]` block, a quoted value such as
`a="x[y]"` has its `[` treated as the start of a bracket block. The helper
then collects the remaining text up to `]` as a block, finds no pairs in it,
and `extract_pairs` raises
`ValueError: no key=value or key: value pairs found inside brackets` instead
of parsing the direct pairs.

In `_bracket_blocks`, ignore `[` characters that occur inside quoted text
outside a bracket block (respecting quote escapes and the `_opens_quote`
token rule), while preserving existing bracket-block extraction, nested and
unclosed bracket errors, and quoted values inside brackets. Replace only the
outer `while index < length:` scan loop statement in `_bracket_blocks`.
