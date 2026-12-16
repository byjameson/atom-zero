# execute_chain erases {previous} in step queries when the skill prompt uses {previous}

`execute_chain` in `src/atomzero/skills.py` documents that a later step query
containing `{previous}` has that placeholder replaced with the previous reply
when `carry_context` is true. However the branch is skipped when the target
skill's prompt itself contains `{previous}` (`uses_previous` is true); the
following `elif "{previous}" in step_query` then replaces the placeholder with
the empty string. A chain step with both a `{previous}` prompt and a `{previous}`
query therefore loses the previous output in its query.

Replace the `if index and carry_context and not uses_previous:` / `elif` block
in `execute_chain` so that when `index and carry_context` are true, a
`{previous}` placeholder in `step_query` is replaced with `previous` even if
`uses_previous` is true, and the labelled previous-output append still happens
only when `uses_previous` is false and the query has no placeholder. Preserve
the no-carry behavior where `{previous}` is replaced with an empty string.
