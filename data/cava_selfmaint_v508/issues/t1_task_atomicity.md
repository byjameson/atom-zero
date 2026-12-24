# routed.route_target short identity prompts

In `src/atomzero/routed.py`, `route_target()` checks only substring terms from IDENTITY and never uses the existing `_short_identity()` helper/SHORT_IDENTITY table, so exact short identity prompts such as 'What can you help me with?' fall through to echo instead of identity.

Exact short identity prompts normalized from the last user turn must route to identity (and to base in route_text when a base path exists); longer prompts with extra words, benign chat, factual and sensitive prompts must keep their existing routes.
