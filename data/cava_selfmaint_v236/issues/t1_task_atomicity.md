# instruction_repair._truncate_sentences splits decimals and URLs

In `src/atomzero/instruction_repair.py`, `_truncate_sentences` scans with
`_SENTENCE_END_RE = re.compile(r"[.!?]+")`, splitting on decimal points and
URL dots. `"Pi is 3.14. It is useful."` truncates to `"Pi is 3."`, a URL
truncates to `"https://example."`, and already-valid count=2/3 answers receive
extra candidates that fail `instruction_check.check_reply`.

`_truncate_sentences` must treat sentence boundaries consistently with
`atomzero.instruction_check.sentences` so decimals and URLs do not split
sentences, while preserving standard sentence truncation, closing quotes,
exact-count no-op and invalid-limit no-op behavior.
