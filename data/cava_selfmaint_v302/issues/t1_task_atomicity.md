# copy_tool._decode_value accepts malformed quoted values

In `src/atomzero/copy_tool.py`, `_decode_value` only checks that a quoted value starts and ends with the quote character, so interior unescaped quotes or trailing characters (`a="foo"bar"`, `a="x" b="y"`, `a='x'y'`) are silently folded into the parsed value instead of raising `ValueError`.

`_decode_value` must scan for the first unescaped matching closing quote, require it to be the final character of the value, and raise the existing `ValueError` for unterminated/interior-quote/trailing-text cases while preserving escaped quotes, separators, empty values, unquoted embedded quotes and round trips.
