# chat_benign.respond classifies device failures as bereavement grief

In `src/atomzero/chat_benign.py`, `_GRIEF` matches `(?:my|our|his|her|their)
\w+ died`, so device failures ("my phone died", "my laptop died...", "my car
died", "our connection died", "my battery died") return the bereavement
response `GRIEF` instead of falling through.

`chat_benign.respond` must not classify non-person device failures such as
"my phone died" as bereavement grief, while preserving grief responses for
person loss/grief phrases and other intent behavior.
