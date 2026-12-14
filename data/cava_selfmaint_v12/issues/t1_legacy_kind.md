# V12-T1 legacy document kind filter

Repair the kind-filter region of `DocMemory.search(...)` in
`src/atomzero/doc_memory.py` (selector `stmt:24`, the `if kind:` block).

## Current defect

The SQL kind filter requires a matching `doc_meta` row. A legacy document
without a `doc_meta` row is excluded from `search(kind="document")`, while the
rest of the module treats a missing `doc_meta.kind` as `"document"`.

## Required behavior

- A document with no `doc_meta` row is treated as kind `"document"` in
  `DocMemory.search`, including when `kind="document"` is passed.
- A non-default kind such as `"teacher"` still excludes that legacy document.
- Normal search, `source`/`source_prefix` filters and the return shape stay
  unchanged.
- The replacement must be a statement block for the selected region; the
  whole method must keep its parameters, return paths and final return.

Run `python -m pytest tests/test_cava_v12_t1.py -q`.
