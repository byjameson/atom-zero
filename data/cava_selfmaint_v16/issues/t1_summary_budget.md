# V16-T1 extractive summary char budget

Repair `extractive_summary(...)` in `src/atomzero/doc_memory.py`.

## Current defect

`text` is cut at `max_chars`, but the returned `sentences` list still contains
every selected sentence, including sentences absent from `text` (for example
`text='Alpha beta gamma. De'` with all three sentences).

## Required behavior

- `text` equals `" ".join(sentences)` and never exceeds `max_chars`.
- Only sentences represented in `text` remain in `sentences`.
- If the first selected sentence alone exceeds `max_chars`, include a
  truncated copy of that sentence as the only item.
- Keep `max_sentences`, `candidates`, sentence scoring/selection order and the
  non-truncated behavior unchanged.

Run `python -m pytest tests/test_cava_v16_t1.py -q`.
