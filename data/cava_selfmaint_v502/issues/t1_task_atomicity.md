# plan_audit.load_session_plan_runs deep JSON RecursionError

json.loads() on deeply nested valid JSON raises RecursionError; load_session_plan_runs() does not catch it and main() only catches (OSError, ValueError), so malformed session memory crashes with a traceback instead of clean ValueError / CLI exit 2.

Deeply nested JSON must raise ValueError from load_session_plan_runs; main(['--session', path, '--json']) must return 2 with an atomzero-plan error and no traceback. Valid and ordinary malformed JSON keep existing behavior.
