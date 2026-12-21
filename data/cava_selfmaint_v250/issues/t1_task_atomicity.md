# format_router.route_format applies arithmetic before refusal checks

In `src/atomzero/format_router.py`, `route_format` runs `_NUMBER_ONLY` arithmetic
before its `_REFUSAL` check, so number-only prompts replace refusal or
safety-filtered replies with a computed number even though the module promises
refusals are returned unchanged.

`format_router.route_format` must return refusal/safety-filtered replies
unchanged before applying number-only arithmetic, while still computing
number-only answers when the reply is empty or non-refusal and preserving
one-sentence, opener and normal arithmetic behavior.
