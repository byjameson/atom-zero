# chat_human.format_skill unanchored count match and huge-digit ValueError

In `src/atomzero/chat_human.py`, The count phrase regex matches 'count' inside words like discount/account/recount, so `format_skill('apply discount to five items')` returns 'One, two, three, four, five.'; `format_skill('count from one to ' + '9'*5000)` raises `ValueError: Exceeds the limit (4300 digits)` instead of returning None.

`format_skill` must require a word boundary before `count` and wrap numeric target conversion in `try/except (OverflowError, ValueError)` returning None on invalid/huge targets, preserving valid count phrasing and other format skills.
