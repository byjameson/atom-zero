# teacher_provider.TeacherProvider nonfinite timeout OverflowError

In `src/atomzero/teacher_provider.py`, `TeacherProvider.__init__` converts timeout with int(timeout) but catches only (TypeError, ValueError); float inf/-inf and Decimal Infinity raise raw OverflowError instead of TeacherProviderError.

Non-finite timeout values must raise TeacherProviderError; finite integer and numeric-string timeout clamping to 1..300 and all other constructor behavior stay unchanged.
