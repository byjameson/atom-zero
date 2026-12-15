# V48-T1 ResearchQueue.add keeps a phantom item when saving fails

Repair the `self._save()` call inside `ResearchQueue.add` in
`src/atomzero/research_queue.py` (`find:self._save()` scoped to `add`).

## Current defect

The item is appended to `self.items` before `_save()`; if saving raises (disk
full, permission error), the exception propagates but memory keeps the new item
while the file is unchanged.

## Required behavior

- When `_save()` raises, `self.items` is restored to the on-disk state
  (`self._reload()`) before the original exception propagates.
- Success path unchanged: the item is persisted and returned as a deep copy;
  duplicate detection, validation and id generation stay the same.
- Replace only the `self._save()` call with a try/except that reloads and
  re-raises. Do not change other methods.

Run `python -m pytest tests/test_cava_v48_t1.py -q`.
