# REJECT: v52 repo scaffold with isolated verifier (0/3)

Status: **0/3**, all turn limits. The v51 integrity hole is closed: test edits
no longer score, and no OOM occurred with the smaller context. The blocker is
the policy's repo-level behavior, not the verifier.

## Result

| repo | status | turns | hidden isolated tests |
|---|---|---:|---|
| `storekit` | turn_limit | 10 | fail |
| `textstat` | turn_limit | 10 | fail (pristine tests; its `tests/` edits ignored) |
| `gridworld` | turn_limit | 10 | fail |

- Transcript SHA-256:
  `adebe38fd49413a1855a47ee6c4d66f87ac4db4d66620288842199408f9d3e85`
- No markers, 0 format violations, 0 CUDA OOM warnings.
- Local copy: `data/terminal_tool_v52/rollout/`

## Observed failures

- **Wrong paths:** `cat cart.py` repeated 4x although the file is
  `storekit/cart.py`; the truncated last-3 history dropped the `find` output.
- **Test tampering no longer helps:** `textstat` kept editing
  `tests/test_readability.py`; the verifier ran pristine `.verify_tests`, so
  score stayed 0.
- **No heredoc and no source fix:** all repos stayed on `sed`/`cat` and never
  reached a green source change.

## Decision

- Do not scale this repo scaffold as-is: the 3B policy cannot locate files or
  keep a repo map after context truncation.
- Keep the isolated verifier for every future repo run; it is now the default
  repo-mode check.
- Do not jump to Terminal-Bench. A repo-level agent needs a planner/file-map
  stage (target file, test command, failing tests) before the repair policy.
- No release, capability, safety or ASI/RSI claim. TB 4.1.0 remains **0/3**,
  held out.
