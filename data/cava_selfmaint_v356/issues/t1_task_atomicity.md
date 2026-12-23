# answerability._normalize_profile huge-int prevalence Overflows

In `src/atomzero/answerability.py`, _normalize_profile accepts or crashes on non-numeric/out-of-range prevalence including oversized JSON ints, leaking OverflowError instead of ValueError/invalid_profile.

Validate prevalence values as finite numbers within range before arithmetic; reject non-numeric/out-of-range/oversized ints with ValueError so load_profile raises ValueError and AnswerabilityGate disables with invalid_profile, preserving valid profiles.
