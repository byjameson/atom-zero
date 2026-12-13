# v38 frozen validation plan

Fresh validation for the v38 full tool-call data branch. It is frozen before
any Kaggle collection and does not reuse the v37 validation tasks.

## Tasks

| task | kind | prompt | success |
|---|---|---|---|
| `sum_squares` | code | Fix `sum_squares` in `buggy.py` so all tests in `test_buggy.py` pass. | completion marker and pytest exit 0 |
| `strip_vowels` | code | Fix `strip_vowels` in `buggy.py` so all tests in `test_buggy.py` pass. | completion marker and pytest exit 0 |
| `git-latest-tag` | shell | Print the most recent git tag. | output contains `v2.0` |
| `hidden-file-count` | shell | Count the hidden files in the current directory. | output equals `2` |

Both code tasks were checked locally: the buggy source fails pytest and the
fixed source passes. The shell fixtures were executed locally with Git Bash;
see `data/terminal_tool_v38/verification.json`.

No Terminal-Bench task text, cache or command is used.
