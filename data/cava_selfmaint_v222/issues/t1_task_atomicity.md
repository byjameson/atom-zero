# jobs._safe_relative_name accepts Windows reserved device names

In `src/atomzero/jobs.py`, `_safe_relative_name` accepts Windows reserved
device names case-insensitively, with extensions and in path components
(`CON`, `con.txt`, `PRN`, `aux.log`, `NUL`, `COM1`, `LPT9`, `sub/CON.txt`), so
`JobSpec.validate` and `JobReceipt.validate` accept unsafe input/output paths.

`_safe_relative_name` must reject Windows reserved device names (`CON`, `PRN`,
`AUX`, `NUL`, `COM1-9`, `LPT1-9`, case-insensitive, with extensions and in any
path component) while preserving ordinary safe names, existing traversal/alias
rejections, non-string rejection, and valid `JobSpec`/`JobReceipt` validation.
