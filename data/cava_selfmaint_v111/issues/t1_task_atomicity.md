# clean_question drops the trailing question mark when truncating

`clean_question` in `src/atomzero/hungry.py` normalizes a question, appends a
trailing `?` when one is missing, rejects empty questions and questions shorter
than 8 characters, and then returns `text[:300]`. Because truncation happens
after the `?` is appended, any normalized input longer than 300 characters is
cut before the new terminal `?` arrives (or before an original `?` beyond
position 300), so the returned question can end mid-word without a question
mark. For example, a long question starting `What xxxx...` produces a
300-character string that does not end with `?`.

Replace the selected return statement (base line 58, selector needle
`return text[:300]`) with an expression that keeps the question at or below
300 characters and always ends with `?`: reserve one character for the
terminal question mark, trim trailing whitespace created at the cut, and only
then append `?`. Keep the existing bullet/number stripping, whitespace
collapsing, empty-input return, minimum-length (<8) return, and the added
question mark for inputs that lack one unchanged. The selected region is only
the `return text[:300]` statement.
