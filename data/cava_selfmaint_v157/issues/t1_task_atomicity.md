# Piped JSON with a UTF-8 BOM is rejected

`_read_json` in `src/atomzero/teacher_verification.py` reads a file with
`encoding="utf-8-sig"`, which strips a UTF-8 BOM, but passes stdin to
`json.loads` raw. The same payload therefore succeeds with
`--answer-json file.json` and fails with `--answer-json -`
(`error: invalid JSON in stdin: Unexpected UTF-8 BOM`), which matters because
PowerShell pipes commonly carry the BOM.

Replace the selected `raw = sys.stdin.read()` statement so a leading BOM is
stripped from stdin exactly like the file path does. File input and the error
messages must stay unchanged.
