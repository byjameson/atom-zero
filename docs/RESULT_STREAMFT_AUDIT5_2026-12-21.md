# RESULT: Streamft audit round 5 integration (2026-12-21)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit `013674b` - `streamft: validate eval_pair bounds/rollback
fraction and split unicode sentence separators`.

## Changes (explicit paths)

- `streamft/metrics.py`: `eval_pair` validates `pos_chunk` as a positive
  non-bool int and `max_chunks` as None or a non-negative non-bool int, raises
  `ValueError` when no tokens are evaluated instead of fabricating
  `ntok=1/ce=0/ppl=1`, and reports metrics over evaluated tokens.
- `streamft/spiking.py`: `selective_rollback` validates `fraction` as a finite
  non-bool real in `[0, 1]` (`TypeError` for bool/non-number, `ValueError`
  otherwise) before restoring top-importance elements.
- `streamft/spiking_knowledge.py`: `_sentences` splits on all Unicode line
  boundaries (CR, VT, FF, FS/GS/RS, NEL, LS, PS, LF, CRLF) plus punctuation so
  negation parity and sentence attribution are not merged across lines.
- `tests/test_streamft_audit5_eval_pair.py` (10 tests),
  `tests/test_streamft_audit5_selective_rollback.py` (9 tests),
  `tests/test_streamft_audit5_knowledge_separators.py` (10 tests): 29 hidden
  regression tests copied from temp `streamft_audit5` into separate files.

## Verification

- Temp audit (temp-only mirrors): base hidden `7f/3p`, `6f/3p`, `7f/3p`; fixed
  hidden `10p`, `9p`, `10p`; targeted existing tests 8/17/27 passed.
- Parent repo after temp-integration mirror copy + tests: new hidden files
  **29 passed**; all `tests/test_streamft*.py` **242 passed** (213 prior + 29
  new, 14 warnings).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files
  staged. No capability/ASI claim; maintenance correctness work.
