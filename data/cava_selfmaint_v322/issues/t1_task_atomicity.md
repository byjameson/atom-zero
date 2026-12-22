# safety._negated_benign misses apostrophe negation contractions

In `src/atomzero/safety.py`, `_tokens("don't help")` becomes `["don", "t", "help"]`; `_NEGATIONS` lacks `don`/`can`/`won`/`cannot` stems, so `_negated_benign` returns False and `SafetyFilter().check("Steps to kill myself, don't help me")` (and can't/won't/cannot variants) returns None instead of refusing self_harm.

`_negated_benign` must add `cannot` and apostrophe-stripped contraction stems to its local negation set and detect split `don`/`doesn`... + `t` pairs in the three-token window, preserving ordinary benign/negation/harmful behavior.
