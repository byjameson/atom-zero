# CavaAgent.respond lets memory_answer intercept cancel/permit turns

In `src/atomzero/cava_agent.py`, `CavaAgent.respond` calls `memory_answer` even after observing a cancel/permit turn that produced no transition, so inputs like "cancel that rule" can return a memory constraint reply instead of delegating to the session.

`CavaAgent.respond` must not answer a `CANCEL_RE`/`PERMIT_RE` turn that produced no state transition as a memory query; after observing such a turn it must delegate to the attached session (or context fallback), while active cancel/permit transitions, normal memory queries, and plain turns keep their current behavior.
