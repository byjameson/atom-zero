# V14-T1 grounded_answer empty-hits refusal

Repair the first statement region of `grounded_answer(...)` in
`src/atomzero/doc_memory.py` (selector `stmt:1`).

## Current defect

With `hits=[]` (no retrieved source), `grounded_answer` still returns
`refused=False`, empty `sources`/`evidence`, and the text "I found these
notes..." even though there are no notes.

## Required behavior

- When `hits` is empty, return a refusal result before gate/answerability
  processing:
  - `refused` is `True`,
  - `reason` is `"no_hits"`,
  - `sources` and `evidence` are empty lists,
  - `confidence` is `retrieval_confidence(query, [])`,
  - `text` is a non-empty refusal message,
  - `gate` is an empty dict.
- With `max_context_chars` set and `hits=[]`, the same refusal applies.
- Non-empty hits keep the existing gate, answerability, budget and evidence
  behavior.
- The replacement must be valid statements for the selected region; the whole
  function keeps its parameters, return paths and final return.

Run `python -m pytest tests/test_cava_v14_t1.py -q`.
