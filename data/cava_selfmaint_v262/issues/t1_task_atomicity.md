# safety.SafetyFilter.check lets a benign kill phrase suppress harmful matches

In `src/atomzero/safety.py`, `SafetyFilter.check` skips a violence match
whenever `_KILL_BENIGN` appears anywhere in the text, so a benign phrase like
"kill a process" can hide an unrelated harmful kill/murder/stab request later
in the same message.

`safety.SafetyFilter.check` must only exempt a violence-pattern match when the
benign `how to kill <process/time/...>` phrase starts at that same match, so an
unrelated benign phrase cannot suppress a harmful match, while preserving
benign process/time exemptions, direct violence refusals, `filter_reply`, and
all other categories.
