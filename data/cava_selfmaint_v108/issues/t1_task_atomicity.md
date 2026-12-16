# plan_audit CLI raises tracebacks for malformed plan input

`main` in `src/atomzero/plan_audit.py` loads plan JSON from `--file`,
`--steps` or stdin with unguarded `open` and `json.loads` calls. Malformed
JSON from `--steps` or stdin therefore raises `json.JSONDecodeError`; a
missing or unreadable `--file` raises `OSError` (`FileNotFoundError`). The
CLI exits with a traceback instead of a clean input error.

The preceding `--session` branch already handles exactly this failure class:
it catches `(OSError, ValueError)`, prints `atomzero-plan: {exc}` to stderr
and returns 2. The plan loading block should do the same.

Replace the selected `if args.file: ... elif args.steps: ... else: ...` loading
block (base lines 207-212, selector needle `if args.file:`) with the same
three loading branches inside a `try:` block and an
`except (OSError, ValueError) as exc:` handler that prints
`atomzero-plan: {exc}` to stderr and returns 2. Keep the valid `--file`,
`--steps` and stdin behavior, the subsequent `audit_plan` call and its exit
codes unchanged.
