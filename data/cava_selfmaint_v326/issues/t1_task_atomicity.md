# copy_router._detect_format selects explicitly negated formats

In `src/atomzero/copy_router.py`, `route_copy('Copy these pairs, not in JSON: a=1; b=2')` and `not as JSON`/`instead of JSON`/`rather than JSON`/YAML variants return `format='json'` (or `'yaml'`) and render the negated format instead of default kv.

`_detect_format` must strip negated format phrases (`not/no/do not/never [use] [in|as|into|of] <format>` and `instead of/rather than <format>`, including simple conjunctions) before the positive JSON/YAML search, preserving existing behavior.
