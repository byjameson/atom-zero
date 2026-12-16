# CI tokenizers pin (2026-12-16)

The v96-v98 package push (`702b6638`) turned CI red with 40 failures, all in
tokenizer-dependent training/adapter tests. The root cause was environmental,
not the package data: the workflow installed the newest `tokenizers` release
(1.0.0), which removed legacy `Tokenizer.token_to_id` and `Tokenizer.encode`
methods used by the CPU test fixtures. Local runs on `tokenizers 0.23.3`
passed (2963 passed).

Fix: pin the project dependency to `tokenizers>=0.15,<1` in `pyproject.toml`
(commit `6189af0c`). The workflow's `pip install -e .` now downgrades the
pre-installed 1.0.0 wheel to a compatible 0.23.x release before tests run. No
workflow YAML change was possible with the current token scope, and no test
logic or gate artifact was changed.

Verification: the follow-up CI run must show all tokenizer tests green; the
pin does not alter any gate result or the v96-v98 evidence.
