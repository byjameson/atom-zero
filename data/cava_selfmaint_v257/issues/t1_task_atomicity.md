# copy_tool.parse_rendered accepts non-standard JSON constants

In `src/atomzero/copy_tool.py`, `parse_rendered` calls `json.loads` without a
strict constant parser, so non-standard JSON constants `NaN`, `Infinity` and
`-Infinity` are accepted.

`copy_tool.parse_rendered` must reject the non-standard JSON constants `NaN`,
`Infinity` and `-Infinity` with `ValueError`, while preserving valid JSON
object parsing, duplicate-key rejection, non-object rejection, malformed-JSON
errors and KV/YAML parsing.
