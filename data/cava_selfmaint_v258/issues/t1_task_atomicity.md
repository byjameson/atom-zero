# instruction_verifier misses single-key JSON instructions

In `src/atomzero/instruction_verifier.py`, `_parse_json_keys` only scans
`_KEY_RUN_RE` runs requiring two or more JSON key words, so instructions like
"Return JSON with the key name." return no `json_keys` rule.

`instruction_verifier.parse_check` must recognize JSON instructions that
specify a single key/field and return `("json_keys", {"keys": [...]})`, while
preserving multi-key parsing, family precedence, and non-JSON prompts
returning no `json_keys` rule.
