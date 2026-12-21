# teacher_verification._validated_result accepts inconsistent result shapes

In `src/atomzero/teacher_verification.py`, `_validated_result` checks only
verified conflicts/weak claims; inconsistent empty/conflicted/insufficient_support/
no_sources/verified results can still build events (even promotable).

`_validated_result` must reject internally inconsistent result shapes before
`verification_event` builds an event: `empty` must have zero claims/conflicts/
sources, `conflicted` must have at least one conflict and claim, `unverified`/
`insufficient_support` must have a weak or unsupported claim, `unverified`/
`no_sources` must have supported claims with zero sources, and `verified` must
have at least one claim, while preserving every shape `verify_answer` actually
produces.
