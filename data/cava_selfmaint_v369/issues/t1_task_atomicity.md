# sandbox.run_command infinite timeout OverflowError

In `src/atomzero/sandbox.py`, int(float(inf)) raises OverflowError outside the except (TypeError, ValueError) guard instead of the documented ValueError('timeout must be an integer').

Add `OverflowError` to the timeout conversion `except` tuple.
