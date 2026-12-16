# min_items crashes on a reply without words

`list_items` in `src/atomzero/instruction_check.py` splits the reply on commas
and semicolons and filters out fragments without words. For a reply that has no
words at all (for example `"**"`, `"="` or `";?"`) the filtered list is empty,
and `last = parts[-1]` raises `IndexError: list index out of range`. A
`min_items` rule therefore crashes the checker instead of reporting zero items.

Replace the selected `last = parts[-1]` statement so an empty list returns 0
items, keeping the marker preference and the existing counting for non-empty
replies.
