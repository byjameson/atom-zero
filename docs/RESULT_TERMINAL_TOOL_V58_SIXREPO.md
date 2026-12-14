# RESULT: v58 six-repo holdout (4/6, strong band)

Status: **4/6**, the pre-registered "strong" band
(`docs/PREREG_TERMINAL_TOOL_V58_SIXREPO.md`). Four of six multi-module repos
were repaired end-to-end; two misses are localized and understood.

## Result

| repo | attempts | result | note |
|---|---:|---|---|
| `slotplan` | 1 | **pass** | simple localization |
| `semvercmp` | 1 | **pass** | simple localization |
| `ringlog` | 1 | **pass** | wrapper `push` → `advance` |
| `ratelimit` | 1 | **pass** | method `allow` → `refill_tokens` |
| `depsolve` | 5 | fail | `install_order` rewrites failed twice; fallback `format_order` also failed |
| `jsonptr` | 5 | fail | primary `walk` failed twice; `parse_pointer` replies were rejected (not function-only blocks) |

- Transcript SHA-256:
  `e8d488749dfa34147a094e2dcf004bc73d8dd406a8fbe980686e804386ba9340`
- Bundle `c7f62549...`; isolated pristine verifier; 7B endpoint.
- Local copy: `data/terminal_tool_v58/rollout/`

## What worked

- The call-graph/method localizer found `rank`, `advance`, `refill_tokens` and
  the simple functions; the constrained formatter applied valid rewrites first
  try on all four passes.
- No test tampering and no shell-command regression: 0 apply errors on the four
  passes.

## Misses

1. `depsolve`: traceback-only localization correctly chose `install_order`, but
   the 7B's two rewrites did not satisfy the ordering tests; the next candidate
   (`format_order`) was unrelated. Needs more retries or a stronger model for
   topological ordering.
2. `jsonptr`: the localizer picked `walk` (test-body call) instead of the
   wrapper→`parse_pointer` chain; the later `parse_pointer` replies included
   non-function statements and were rejected by the AST formatter. Localizer
   ranking and output-format recovery need work.

## Decision

- Repo-level repair is real at 4/6 on a larger set; do not rerun this holdout.
- Next: improve localizer ranking (prefer wrapper→helper when the test calls a
  method/wrapper) and allow a format-repair retry when a python block contains
  stray imports/statements.
- In parallel, prepare the Terminal-Bench agent pre-registration (planner +
  discovery + repo repair), but do not run TB until the agent integration is
  verified.
- No release, capability, safety or ASI/RSI claim. TB 4.1.0 remains 0/3 and
  held out.
