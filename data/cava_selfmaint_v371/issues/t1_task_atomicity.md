# feedback.FeedbackStore._next_id malformed stored ID

In `src/atomzero/feedback.py`, isdigit() is true for huge digits or unicode digits but int() raises ValueError, so a malformed stored ID blocks FeedbackStore.add.

Wrap `nums.append(int(value[1:]))` in `try/except ValueError: continue`.
