# Pre-registration: v58 six-repo holdout (7B + call-graph + retries)

Status: **frozen before the scored run**. Scales the v57 stack from 3 to 6
multi-module repos with all localization modes.

## Candidate (unchanged from v57)

- `Qwen/Qwen2.5-Coder-7B-Instruct`, 4-bit nf4, greedy, 448 tokens
- free Colab T4 + Cloudflare tunnel; `/health` reports the 7B model
- call-graph localizer: test name/body → method helper → direct callees →
  traceback → fallback
- constrained python-function formatter (one block, AST checks, unchanged body
  rejected), 2 attempts per candidate, 6 total
- isolated pristine `.verify_tests` verifier

## Frozen holdout

| repo | modules | tests | failures | localization mode |
|---|---:|---:|---:|---|
| `slotplan` | 4 | 6 | 2 | simple `max_non_overlapping` |
| `semvercmp` | 5 | 5 | 2 | simple `compare_versions` |
| `ringlog` | 5 | 6 | 2 | wrapper `RingBuffer.push` → `advance` |
| `jsonptr` | 5 | 5 | 2 | wrapper `Document.resolve` → `parse_pointer` |
| `ratelimit` | 5 | 5 | 2 | method helper `TokenBucket.allow` → `refill_tokens` |
| `depsolve` | 5 | 6 | 2 | traceback-only `install_order` |

- root `data/terminal_tool_v58/repos/`, bundle
  `c7f625493637fc8abef62c58a47558e3b6e0357c324cc77c5dc39faa9979e60b`
  (46 files)
- fixed overlays under `data/terminal_tool_v58/fixed/`; independently verified
  (all 6 buggy fail with 2 failures, all 6 fixed pass)
- no repo was used for training or smoke tests.

## Decision bands

- **6/6:** the stack generalizes across six repos; proceed to the
  Terminal-Bench agent pre-registration (planner/discovery first).
- **4-5/6:** strong; fix the next miss on a new holdout.
- **2-3/6:** partial; localization or retry budget still insufficient.
- **0-1/6:** blocker; stop scaling and revisit the model/decomposition.

One scored run, no reruns or cherry-picking. Transcripts:
`data/terminal_tool_v58/rollout/`.

No release, capability, safety or ASI/RSI claim. TB 4.1.0 remains 0/3 and held
out until a separate pre-registered evaluation.
