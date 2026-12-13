# v39 frozen validation plan

Fresh validation for the v39 data branch. It is frozen before any teacher
collection and does not reuse the v37 or v38 validation tasks.

## Tasks

| task | kind | prompt | success |
|---|---|---|---|
| `median_of_three` | code | Fix `median_of_three` in `buggy.py` so all tests in `test_buggy.py` pass. | completion marker and pytest exit 0 |
| `product_of_list` | code | Fix `product_of_list` in `buggy.py` so all tests in `test_buggy.py` pass. | completion marker and pytest exit 0 |
| `git-commit-count` | shell | Count the commits in the current git repository. | output equals `3` |
| `newest-file` | shell | Print the name of the newest regular file in the current directory. | output equals `newest.txt` |

Both code tasks were checked locally: the buggy source fails pytest and the
fixed source passes. The shell fixtures were executed locally with Git Bash;
see `data/terminal_tool_v39/verification.json`.

## Planned rollout protocol

If a v39 adapter is trained, each task gets a fresh disposable Linux directory.
The model receives the same one-command-per-turn SYSTEM contract as the
teacher collection, with at most 8 turns, greedy 192-token decoding and a 30
second command timeout. Code success requires the completion marker and a
passing hidden pytest; shell success uses the frozen output criteria above.

No Terminal-Bench task text, cache or command is used.
