# version_diff.split_blocks rewrites Unicode line separators

In `src/atomzero/version_diff.py`, `split_blocks` calls `raw.splitlines()`,
which splits on Unicode line separators U+2028/U+2029/U+0085 inside a paragraph;
joining lines with `\n` then converts those characters to real newlines and
mutates document content.

`version_diff.split_blocks` must split paragraphs and normalize horizontal
whitespace without altering Unicode line-separator characters
(U+2028/U+2029/U+0085) inside a block or converting them to `\n`, while
preserving CRLF/CR handling, blank-paragraph splitting and empty/non-string
behavior.
