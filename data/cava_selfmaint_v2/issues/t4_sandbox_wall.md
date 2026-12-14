# V2-T4 - sandbox wall clock

Replace `src/atomzero/sandbox.py::run_tests` and
`research/structured_controller.py::ToolSession.run_tests`.

## Behavior

- `sandbox.run_tests` results include `wall_seconds` (float, >= 0) and keep
  `timed_out`.
- A command that exceeds the timeout reports `timed_out: True` and
  `wall_seconds` at least the timeout.
- `ToolSession.run_tests` results include `wall_seconds` and `timed_out` from
  the sandbox result, without removing `passed`, `returncode`,
  `tests_passed`, `tests_failed` or `output`.
- Do not change `run_command` return keys.

Run `python -m pytest tests/test_cava_v2_t4.py -q`.
