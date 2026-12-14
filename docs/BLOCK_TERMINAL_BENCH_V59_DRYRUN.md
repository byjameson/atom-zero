# BLOCK: Terminal-Bench v59 dry-run failed (0 reward)

Status: **dry-run prerequisite failed**, so the fresh six-task Terminal-Bench
4.1.0 evaluation in `docs/PREREG_TERMINAL_BENCH_4.1_V59.md` is **not run**.

## What was built

- A local Harbor task `atomzero/v51-storekit` from the v51 `storekit` repo:
  `python:3.12-slim`, repo copied to `/app`, pytest verifier `python -m pytest
  -q`, reward 1 only when the suite is green.
- `research/terminal_bench/atomzero_repo_agent.py`: discovery (`ls`, `find`,
  README, pytest), call-graph/method localizer, constrained python-function
  formatter, base64 file writes, visible pytest retries, fallback command loop.
- Model: the 7B Colab endpoint (`/generate`, health 7B).

## Dry-run result

| item | value |
|---|---|
| Harbor job | `v59-dryrun` |
| trials | 1, 0 exceptions |
| runtime | 1m 31s |
| reward | **0** |
| task | `atomzero/v51-storekit` |
| local artifact | `data/terminal_bench/v59_dryrun/` |

The integration itself worked:

- container discovery and `/app` detection;
- localizer chose `storekit/checkout.py::checkout`, then its helper
  `discount_percent`;
- every model reply was parsed by AST and written to the container; pytest ran
  after each attempt (visible failures fed back).

The repair failed on quality:

- the 7B's `checkout` rewrites kept the original per-line discount loop
  (`discount += line * discount_percent(line) // 100`) instead of applying the
  tier once to the cart subtotal; tests stayed red;
- the fallback `discount_percent` rewrite invented tier values (511/136) and
  then returned the original body, which the formatter correctly rejected.

## Decision

- Per the pre-registration, do **not** run the six frozen TB tasks until this
  dry-run is green. The 0/3 public Terminal-Bench record is unchanged.
- Next attempt: improve the repair prompt/derivation (ask for a short formula
  plan before the function) or use a stronger model, then re-run the dry-run;
  only then run v59.
- No release, capability, safety or ASI/RSI claim.
