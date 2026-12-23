# briefing._tag_audit_event_line non-list task_ids

In `src/atomzero/briefing.py`, `_tag_audit_event_line()` builds the IDs suffix with `', '.join(f'#{value}' for value in event.get('task_ids', []))` without checking the type. An event with int/None/float `task_ids` raises TypeError, while dict/string task_ids iterate keys/characters into bogus `#...` ids.

`_tag_audit_event_line()` must render a tag-audit event line without raising or inventing ids when `task_ids` is not a list/tuple: non-list/None/string/dict values are ignored (no `[#...]` suffix), while list/tuple task_ids and the rest of the line stay unchanged.
