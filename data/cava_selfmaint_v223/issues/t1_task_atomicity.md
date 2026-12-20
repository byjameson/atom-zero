# copy_router.detect_copy_request scans raw bracket pair values

In `src/atomzero/copy_router.py`, `detect_copy_request` runs `_is_question`,
`_ANALYSIS_RE`, and `_COPY_INTENT_RE` on the raw prompt, so `[...]` pair
values containing `?` or analysis words (`summary`, `explain`) wrongly
suppress valid copy requests, while a pair value containing `copy these pairs`
falsely satisfies the copy-intent check for a prompt with no explicit
instruction.

`detect_copy_request` must run question/analysis/copy-intent checks on
bracket-stripped text (`_BRACKET_RE.sub(" ", text)`), preserving rejection of
real questions/summaries, valid bracket copy requests, trailing
copy-after-pairs requests, format detection, and malformed-input handling.
