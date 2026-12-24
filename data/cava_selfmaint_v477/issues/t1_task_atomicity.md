# answerability._score_entropy large finite overflow

In `src/atomzero/answerability.py`, `_score_entropy()` sums raw scores; large finite scores such as `[1e308, 1e308]` overflow `sum()` to inf so probabilities underflow to 0 and entropy becomes 0.0 instead of the normalized uniform ~1.0.

Large finite scores must normalize without overflow (scale invariant; equal huge scores -> entropy ~1.0); non-finite/malformed scores must not crash and stay finite in [0,1]; ordinary/negative/zero/single distributions stay unchanged.
