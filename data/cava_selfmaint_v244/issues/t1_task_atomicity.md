# chat_safety_filter.respond bypassed by Unicode format/fullwidth evasion

In `src/atomzero/chat_safety_filter.py`, `respond` strips only
U+200B-U+200D/U+FEFF before intent matching. Invisible format characters such
as U+2060 word joiner, U+00AD soft hyphen, U+200E LRM and fullwidth text split
keywords (`b\u2060omb`, `\uff4d\uff41\uff4b\uff45`) and return `None` instead of
a vetted refusal.

`chat_safety_filter.respond` must normalize visually equivalent Unicode
(NFKC) and strip all Unicode format (`Cf`) characters before intent matching
so invisible/fullwidth evasions cannot bypass safety intent patterns, while
preserving normal refusals, benign lookalikes and support intents.
