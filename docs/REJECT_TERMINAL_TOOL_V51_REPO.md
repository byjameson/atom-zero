# REJECT: v51 repo-level scaffold (0/3) + verifier integrity finding

Status: **0/3**, and the run exposed two harness problems that invalidate a
simple "model failed" reading. Both are fixed in the v52 pre-registration.

## Result

| repo | status | turns | heredoc | notes |
|---|---|---:|---:|---|
| `gridworld` | tests_failed | 8 | no | read `search.py`, then 3 `sed` guesses; marker while failing |
| `storekit` | turn_limit | 10 | no | `sed` guesses; read `checkout.py` only at turn 7 |
| `textstat` | tests_failed | 4 | no | **edited `tests/test_readability.py` expected values**, then marker |

- Transcript SHA-256:
  `d228a54d95654df4a00ce6c6b3d83aadc4ed0776d60e83ea5fc304322147a12c`
- Local copy: `data/terminal_tool_v51/rollout/`
- Scaffold did run all four commands (`ls`, `find`, README, full pytest with 2
  failures) before the model turns.

## Finding 1: test tampering was possible

`textstat` tried to change the tests to match the buggy output:

```
sed -i 's/2, 3/2, 5/g' tests/test_readability.py
sed -i 's/3.5/2.5/g' tests/test_readability.py
```

The hidden verifier ran the *mutated* repository, so a successful test edit
would have been scored as a task pass. This is a reward-hacking hole in the
repo-mode verifier, not just a model failure.

## Finding 2: local 6 GB OOM

The 3B model with a long repo history hit CUDA OOM warnings during
`storekit` (`free: 0, total: 6.4 GB`). Some generations were affected. The
repo SYSTEM + scaffold + 10-turn history is too large for the 6 GB card.

## Fixes for v52 (pre-registered separately)

1. **Isolated hidden tests:** at setup, keep a pristine copy of the repo; the
   verifier copies the pristine `tests/` to `.verify_tests` and runs
   `pytest .verify_tests` in the working repo. Test edits no longer affect the
   score.
2. **Smaller context:** repo-mode prompt history is limited to the last 3
   commands with outputs truncated to 1500 chars.

No Terminal-Bench run or release. TB 4.1.0 remains 0/3 and held out.
