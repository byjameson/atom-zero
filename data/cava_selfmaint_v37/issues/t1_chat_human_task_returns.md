# V37-T1 ChatHuman task updates return internal dicts

Repair three `return task` statements in `src/atomzero/chat_human.py`:

1. `ChatHuman.set_task_priority` — `find:return task`
2. `ChatHuman.set_task_tags` — `find:return task`
3. `ChatHuman.reschedule_task` — `find:return task`

## Current defect

Each method updates the live task in `self.data["tasks"]`, saves, and returns
that same dict. A caller mutating the result changes the stored task; the next
save persists the mutation.

## Required behavior

- Each method returns an independent copy of the updated task; every field
  (`id`, `text`, `status`, `created`, `completed`, `due`, `priority`, `tags`
  and the per-method stamp) keeps its value.
- `self.data["tasks"]` keeps the values the methods just wrote after callers
  mutate the returned dict.
- Missing ids still return `None`; invalid priority/due still raise. The
  existing validation errors are unchanged.
- Replace only the three `return task` statements; keep the update and
  `self.save()` logic. Do not change other methods.

Run `python -m pytest tests/test_cava_v37_t1.py -q`.
