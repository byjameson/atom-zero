# V15-T1 extractive summary char budget

Repair `extractive_summary_units(...)` in `src/atomzero/doc_memory.py`.

## Current defect

`text` is cut at `max_chars`, but `sentences` and `citations` still contain all
selected sentences, including sentences absent from `text` (for example
`text='Alpha beta gamma. De'` while three sentences are returned).

## Required behavior

- `text` equals `" ".join(sentence["text"] for sentence in sentences)` and
  never exceeds `max_chars`.
- Only sentences represented in `text` remain in `sentences`; `citations`
  contains exactly the unique citations for those sentences in first-seen
  order.
- If the first selected sentence alone exceeds `max_chars`, include a copy of
  it truncated to `max_chars` as the only sentence (and its citation), without
  mutating the input unit.
- Keep `max_sentences`, `candidates`, sentence selection order and the
  non-truncated behavior unchanged.

Run `python -m pytest tests/test_cava_v15_t1.py -q`.
