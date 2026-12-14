# V3-T4 - command duration

Replace `src/atomzero/sandbox.py::run_command` so every result includes
`duration_ms` (int, >= 0) in addition to the existing `elapsed_seconds`.

## Behavior

- A fast command reports `timed_out: False` and a small non-negative int
  `duration_ms`.
- A command that exceeds the timeout reports `timed_out: True` and
  `duration_ms` at least 900.
- Keep the existing result keys and `run_tests` behavior.

Run `python -m pytest tests/test_cava_v3_t4.py -q`.
