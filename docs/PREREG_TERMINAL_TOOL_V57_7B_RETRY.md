# Pre-registration: v57 7B formatter with per-candidate retries

Status: **frozen before the scored run**. v56 (1/3) showed the model often
needs a second attempt on the same candidate after a wrong-but-valid rewrite.
v57 adds a retry budget per localizer candidate and evaluates on a fresh
3-repo holdout.

## Change vs v56

| item | v56 | v57 |
|---|---|---|
| attempts per candidate | 1 | **2** |
| total attempts | 4 | **6** |
| localizer | test name/body → method helper → callees → traceback | unchanged |
| formatter | constrained python block, AST checks, unchanged-body rejection | unchanged |
| model | 7B 4-bit endpoint | unchanged |

After two failed/rejected attempts on a candidate, the next localizer candidate
is used. The prompt includes the updated pytest output on retry.

## Candidate

- `Qwen/Qwen2.5-Coder-7B-Instruct`, 4-bit nf4, greedy, 448 tokens
- free Colab T4 + Cloudflare tunnel; `/health` reports the 7B model
- no adapter; isolated pristine `.verify_tests` verifier

## Frozen holdout

| repo | tests | original | fixed | mode |
|---|---:|---|---|---|
| `queuekit` | 5 | 2 failed, 3 passed | 5 passed | wrapper `pop_next` → helper `rank` |
| `timekit` | 5 | 2 failed, 3 passed | 5 passed | wrapper `next_workday` → helper `is_weekend` |
| `matrixkit` | 5 | 2 failed, 3 passed | 5 passed | simple `matmul` |

- root `data/terminal_tool_v57/repos/`, bundle
  `a1788a5c8c9075831ad39f7bebec1bf424acee601318733954b0b53dfdd5867d`
- fixed overlays under `data/terminal_tool_v57/fixed/`; independently verified
  (buggy fails, fixed passes for all 3)
- call-graph cases: `pop_next` calls `rank`; `next_workday` calls `is_weekend`;
  failing test names do not contain the helpers.

## Decision bands

- **3/3:** the formatter+localizer+retry stack generalizes; scale the repo
  holdout.
- **1-2/3:** real repo repair; keep and fix the next miss.
- **0/3:** record a blocker; stop repo attempts.

One scored run, no reruns or cherry-picking. Transcripts:
`data/terminal_tool_v57/rollout/`.

No release, capability, safety or ASI/RSI claim. TB 4.1.0 remains 0/3 and held
out.
