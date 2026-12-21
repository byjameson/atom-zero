# audit.main lets invalid --aisc-path SystemExit escape

In `src/atomzero/audit.py`, `main` catches only `RuntimeError` around
`run_audit` and `coverage_report`; `resolve_aisc_path` raises `SystemExit` for
an invalid `--aisc-path`, so CLI exits via uncaught SystemExit instead of
printing the standard stderr input error and returning 2.

`audit.main` must convert an invalid `--aisc-path` checkout into the standard
stderr input error with return code 2 in both normal audit and `--coverage`
modes (including `--json`) instead of letting `resolve_aisc_path`'s
`SystemExit` escape, while preserving `resolve_aisc_path`'s own `SystemExit`,
valid checkout discovery, runtime-error handling, summary exit codes and
coverage reporting.
