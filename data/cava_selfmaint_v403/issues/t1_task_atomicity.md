# experts.LocalRegistry.get oversized-int manifest JSON

In `src/atomzero/experts.py`, `LocalRegistry.get()` parses `manifest.json` with `json.loads()` inside `except (OSError, UnicodeDecodeError, json.JSONDecodeError)`. A manifest containing a valid JSON integer with more than Python's 4300-digit conversion limit makes `json.loads()` raise a plain `ValueError` (not `JSONDecodeError`), escaping `get()` and `verify()` raw instead of `RegistryError`, while `list()` already reports that file as a malformed manifest.

`LocalRegistry.get()` must raise `RegistryError` when `manifest.json` cannot be decoded because a JSON integer literal overflows Python's digit limit (plain `ValueError` from `json.loads`), matching the other malformed-JSON cases; valid manifests and existing schema/JSON errors stay unchanged.
