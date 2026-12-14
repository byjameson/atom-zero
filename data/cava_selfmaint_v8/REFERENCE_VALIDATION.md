# v8 reference validation

- Date: 2026-12-14
- Base: detached worktree of `697114e2` (the v8 pre-registration commit)
- Patch: `data/cava_selfmaint_v8/reference_patch.py`
- Hidden tests: `data/cava_selfmaint_v8/hidden/test_t1.py`,
  `test_t2.py`, copied to `tests/test_cava_v8_t1.py`,
  `tests/test_cava_v8_t2.py`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v8_t1.py tests/test_cava_v8_t2.py -q
```

Result: **4 failed, 1 passed**. The failures are the real defects:

- `verify_runs` reported `entries=3` for two valid entries;
- `_validate` returned three entries including the invalid one;
- same-second `ConversationMemory.records()` returned `['first', 'second']`;
- a superseded row created in the same second sorted before an earlier valid
  row.

## 2. Reference fix

```
python data/cava_selfmaint_v8/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v8_t1.py tests/test_cava_v8_t2.py -q
```

Result: **5 passed** in 0.64 s.

## 3. Existing product tests with the fix

```
python -m pytest tests/test_scoreboard.py tests/test_conversation_memory.py -q
```

Result: **57 passed** in 10.04 s. The two fixes do not break the existing
scoreboard or memory behavior.

No agent run was started for this validation.
