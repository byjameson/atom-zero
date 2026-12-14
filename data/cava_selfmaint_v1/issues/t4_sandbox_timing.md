# T4 - sandbox timing fields

Extend `src/atomzero/sandbox.py::run_tests` and
`research/structured_controller.py::ToolSession.run_tests`.

## Behavior

- `sandbox.run_tests` results gain `duration_seconds` (float, >= 0). Keep the
  existing `timed_out` field.
- A command that exceeds the timeout reports `timed_out: True` and a
  `duration_seconds` at least the timeout.
- `ToolSession.run_tests` results include `timed_out` and `duration_seconds`
  copied from the sandbox result, without removing `passed`, `returncode`,
  `tests_passed`, `tests_failed` or `output`.
- Do not change `run_command` return keys.

Run `python -m pytest tests/test_cava_t4.py -q`.
