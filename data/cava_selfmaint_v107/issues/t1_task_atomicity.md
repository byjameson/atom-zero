# instruction_check rejects a valid JSON object after unrelated braces

`check_reply` in `src/atomzero/instruction_check.py` validates `json_keys`
answers with `JSON_RE = re.compile(r"\{.*\}", re.S)`, a greedy pattern. In a
reply such as `Draft {not json} then result: {"name": "Core A", "price": 12}`
the pattern spans from the first `{` to the last `}`, so `json.loads` fails
and a valid object carrying every requested key is rejected as `bad_json`.
The same happens when one JSON object appears after another object that lacks
required keys.

Replace the `if kind == "json_keys": ...` block in `check_reply` with a scan
over every `{` position using `json.JSONDecoder().raw_decode`: skip values
that are not objects, compare lowercased keys as before, accept the first
object that contains all requested keys, and keep the `missing=...` note when
no scanned object has them all. When no object can be decoded, keep the
existing `no_json` / `bad_json` distinction.
