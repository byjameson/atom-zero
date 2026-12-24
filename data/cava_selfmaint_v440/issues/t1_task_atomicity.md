# answerability.AnswerabilityGate.probability non-finite feature

In `src/atomzero/answerability.py`, `AnswerabilityGate.probability()` mixes non-finite extracted features (NaN/inf `top_embedding` from a hit's `embedding_score`) into the linear score; `_sigmoid` then produces NaN/inf and clamping collapses them to 1.0/0.0, so enforce mode can fail open with probability 1.0 instead of treating a non-finite feature as 0.0.

`probability()` must treat non-finite features as 0.0 so NaN/+/-inf embeddings match the zero-embedding baseline and enforce mode still refuses below threshold; finite features, missing scores, mode off, calibration and thresholds stay unchanged.
