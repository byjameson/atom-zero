# self_improve._curriculum_command unmatched quote

In `src/atomzero/self_improve.py`, `_curriculum_command()` calls `shlex.split(template, posix=False)` outside the RunnerError wrapper that protects placeholder formatting; a shell string with an unmatched quote raises raw `ValueError`, aborting `_run_adapter_curriculum()` / `run_loop()` instead of returning the documented error block with `reasons=['command_invalid']`.

Unmatched-quote shell templates must raise `RunnerError` and produce `status='error'`, `reasons=['command_invalid']`, `returncode=None` blocks; valid shlex/list templates, placeholder format errors, empty templates and normal block behavior stay unchanged.
