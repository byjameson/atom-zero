# answerability.extract_features accepts non-finite rerank scores and poisons features

In `src/atomzero/answerability.py`, `extract_features` converts `hit.get("rerank_score")` to `float` with only `(TypeError, ValueError)` handling and no finite check; `NaN`/`+/-inf` and numeric `"nan"` strings poison `top_score`/`second_score`/`score_margin` and derived statistics, and `AnswerabilityGate` clamps NaN to probability 1.0 (`refused=False`).

`extract_features` must convert rerank scores with exception/overflow guards and replace any non-finite score with 0.0 before appending, so every returned feature is finite and `AnswerabilityGate.probability`/`evaluate` produce the same decision as a zero score, while preserving valid finite scores and existing missing/invalid fallback behavior.
