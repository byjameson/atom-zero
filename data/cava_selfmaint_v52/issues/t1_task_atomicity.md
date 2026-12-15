# FeedbackStore.reject keeps the status change when saving fails

Repair the `self._save()` call inside `FeedbackStore.reject` in `src/atomzero/feedback.py`.

## Current defect

FeedbackStore.reject changes the item status and saves. If saving raises, the status change stays in memory while the file on disk is unchanged.

## Required behavior

- On save failure, reload from disk (`self._reload()`) and re-raise.
- Success path unchanged.
- Replace only the `self._save()` call.

Run `python -m pytest tests/test_cava_selfmaint_v52_t1.py -q`.
