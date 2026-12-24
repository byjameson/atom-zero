# defect_scan.scan_paths UTF-8 BOM handling

In `src/atomzero/defect_scan.py`, `scan_paths()` reads Python files with `encoding='utf-8'` instead of `'utf-8-sig'`; a valid UTF-8 BOM leaves U+FEFF so `ast.parse` raises SyntaxError and the file is skipped instead of scanned for duplicate-key/regex findings.

`scan_paths()` must decode BOM-prefixed UTF-8 sources and report their findings like plain files; non-BOM syntax errors, clean files and existing duplicate/regex findings and CLI exit codes stay unchanged.
