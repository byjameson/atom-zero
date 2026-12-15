# v37 reference validation

- Date: 2026-12-15
- Base: detached worktree of `f8dbe731` (the v37 pre-registration commit)
- Patch: `data/cava_selfmaint_v37/reference_patch.py` (three regions)
- Hidden test: `data/cava_selfmaint_v37/hidden/test_t1.py`, copied to
  `tests/test_cava_v37_t1.py`
- Region targets:
  - `src/atomzero/chat_human.py:ChatHuman.set_task_priority:find:return task`
  - `src/atomzero/chat_human.py:ChatHuman.set_task_tags:find:return task`
  - `src/atomzero/chat_human.py:ChatHuman.reschedule_task:find:return task`
- Preserve pre-check: `self.save` and `task` in all three old method sources.

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v37_t1.py -q
```

Result: **4 failed, 2 passed**: mutating the returned dict changed the stored
task for priority, tags, due, and a later `add_task` save persisted the
priority mutation. Missing/invalid-input and visible-field tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v37/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v37_t1.py -q
```

Result: **6 passed** in 5.79 s.

## 3. Three-region find selector smoke test

Each method's `return task` was selected and replaced with
`return copy.deepcopy(task)` in sequence; all three applied through the strict
region path (full blocks rejected since v36) and the suite passed **6/6** in
6.25 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_chat_human.py -q
```

Result: **5 passed** in 7.09 s.

No agent run was started for this validation.
