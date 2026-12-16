# list_items undercounts when more than one segment contains "and"

`list_items` in `src/atomzero/instruction_check.py` counts inline items by
splitting on commas/semicolons and then expanding only the **last** segment on
its first `and`. A list such as "apples and pears, plums and figs" therefore
counts 3 items instead of 4, and "a, b and c and d" also counts 3 instead of 4.
A `min_items` rule rejects answers that do contain enough items.

Replace the selected `if len(pieces) == 2 ...:` statement so every segment is
expanded on all of its whole-word "and" groups, keeping the marker preference
and the existing single-group behavior unchanged.
