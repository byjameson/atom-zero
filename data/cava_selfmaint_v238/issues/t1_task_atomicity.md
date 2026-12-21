# quickstart.main runs destructive reset_demo before validating startup

In `src/atomzero/quickstart.py`, `main` executes `reset_demo(args.docs)`
immediately after argument parsing, before repo validation, HF model
resolution, and asset checks. Invalid options or missing assets abort startup
after the existing demo database has already been deleted.

`quickstart.main` must validate CLI model options and required assets before
executing destructive `--reset-demo`, so a failed startup leaves any existing
demo database intact, while a successful `--reset-demo` still deletes it
before seeding.
