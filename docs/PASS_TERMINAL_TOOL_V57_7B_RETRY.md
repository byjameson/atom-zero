# PASS: v57 7B formatter with call-graph localizer + per-candidate retries (3/3)

Status: **3/3 on the fresh v57 repo holdout**, the top pre-registered band
(`docs/PREREG_TERMINAL_TOOL_V57_7B_RETRY.md`). All three repositories were
repaired end-to-end with isolated verifiers.

## Result

| repo | attempts | path | hidden |
|---|---:|---|---|
| `matrixkit` | 1 | simple `matmul` | **pass** |
| `queuekit` | 1 | wrapper `pop_next` → helper `rank` | **pass** |
| `timekit` | 3 | `next_workday` ×2 failed → helper `is_weekend` | **pass** |

- Model: `Qwen/Qwen2.5-Coder-7B-Instruct`, 4-bit nf4, greedy, 448 tokens,
  served from a free Colab T4 via Cloudflare (`/health` 7B).
- Harness: planner/file map, call-graph localizer (test name/body → method
  helper → direct callees → traceback), constrained python-function formatter,
  AST checks, unchanged-body rejection, 2 attempts per candidate, 6 total.
- Verifier: pristine `tests/` → isolated `.verify_tests`; test edits cannot
  score.
- Bundle: `a1788a5c8c9075831ad39f7bebec1bf424acee601318733954b0b53dfdd5867d`
- Transcript SHA-256:
  `55b9ce4478e963624f723a0269236185c0fd280d1be94495246a19293bd561dc`
- Local copy: `data/terminal_tool_v57/rollout/`

## What the two fixes bought

- **Call-graph descent:** `queuekit` was repaired in one attempt even though the
  failing test names never mention `rank`; the localizer went
  `pop_next → rank`.
- **Per-candidate retries:** `timekit` needed two failed rewrites of
  `next_workday` before descending to `is_weekend`, which passed on attempt 3.
  v56's one-attempt policy would have missed this repo.
- The 7B writes valid full-function rewrites under the constrained channel; no
  `sed`, no test edits.

## Scope

Three small synthetic repos, one scored run. This is **not** Terminal-Bench and
not a general capability claim. TB 4.1.0 remains **0/3** and held out. The next
step, if pursued, is a larger pre-registered repo holdout (more repos, more
modules); Terminal-Bench still needs its own fresh pre-registration and a much
stronger multi-file agent.
