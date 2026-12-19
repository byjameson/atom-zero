# explicit cancel target type is overridden by lexical overlap

`ConversationMemory._match_active` in
`src/atomzero/conversation_memory.py` only checks an explicit
`rule|constraint|policy` or `task` word when the best token-overlap score is
below the 0.12 threshold. A constraint whose text overlaps words in the
cancel request can therefore beat the explicitly named target type: with an
open task "check the task list" and an active constraint "Do not cancel
tasks", `"cancel the task"` revokes the constraint and leaves the task open.

Honor an explicit target type before lexical scoring: if the text names a
rule/constraint/policy or task and that type is eligible, restrict the
candidates to that type (returning None if none exist), then score overlap
among the restricted candidates. Explicit `"Cancel that rule."` must still
revoke the constraint and pronoun/overlap cancels without an explicit type
must keep working.
