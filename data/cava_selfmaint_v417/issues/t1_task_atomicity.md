# answerability._years drops pre-1900 years

In `src/atomzero/answerability.py`, `_years()` filters years with `(?:19|20)\d{2}` although `DATE_RE` accepts 1000-2099. Historical years such as 1066/1776 are dropped, so year features (`novel_date`, `type_answer`, `year_alignment`) are wrong.

`_years()` must keep all 1000-2099 years extracted by `_dates()` so historical dates count as novel/type answers; existing 19xx/20xx years, out-of-range years (2100/999), non-year text and existing feature behavior stay unchanged.
