# recall_router._facts language switch determiner override

In `src/atomzero/recall_router.py`, `_facts()` captures the language-switch candidate in `_LANG_SWITCH` without applying _NOT_A_LANGUAGE; phrases like 'use the new API' set language to 'the' and override a known language.

Determiner switch captures (the, a, an, this, that, case-insensitive) must be ignored so a previously known language survives; genuine language switches still override; initial detection and existing route_recall behavior stay unchanged.
