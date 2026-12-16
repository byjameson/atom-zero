# extract_pairs rejects a normal pair when the text has a bracket aside

`extract_pairs` in `src/atomzero/copy_tool.py` scans for `[...]` blocks and,
when at least one block exists but none looks like a pair block, raises
`ValueError: no key=value or key: value pairs found inside brackets`. A
perfectly normal pair containing a bracketed aside is therefore rejected:
"note: see [appendix]" and "a=1; b=see [appendix]" both fail even though the
pairs are outside the brackets.

Replace the selected `if blocks: raise ...` statement so the bracket error is
kept only when the text does not itself look like key/value pairs; otherwise
parse the text normally. Pure bracket text such as "[hello]" must still raise,
and pair blocks such as "[a=1; b=2]" must still combine.
