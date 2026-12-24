# briefing.render_plan malformed context types

In `src/atomzero/briefing.py`, `render_plan()` assumes any truthy `plan['context']` is an iterable of dicts: non-iterable context raises TypeError, dict context iterates keys and non-dict items raise AttributeError on `.get()`.

Only list/tuple context items that are dicts may render evidence; non-iterable/dict/string contexts and non-dict items must be ignored without raising; valid single/multiple item formatting, tuple context, defaults and text coercion stay unchanged.
