# skills.render_skill negative max_chars

In `src/atomzero/skills.py`, `render_skill()` ends with `prompt[:max_chars]`; negative `max_chars` uses Python negative slice semantics and returns the prompt with trailing characters removed instead of an empty string for a non-positive length cap.

`render_skill()` must return an empty string when an integer `max_chars` is negative; zero, positive caps, None/default, long prompt truncation and placeholder/snippet rendering stay unchanged.
