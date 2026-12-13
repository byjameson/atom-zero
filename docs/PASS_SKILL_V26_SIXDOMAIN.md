# PASS: v30 sixth domain (factorial) on the five-domain adapter

Recorded after the six-domain proposal loop, gate, canonical promotion and
final product gate. All pre-registered criteria in
`docs/PREREG_SKILL_V26_SIXDOMAIN.md` passed. Claims stay narrow: six curated
integer/date domains with adapter-assisted tool synthesis. No autonomous
self-tooling, no general-safety claim, no ASI/RSI claim, no release.

## Verdict

**Passed.** One adapter proposed all six tools, every proposal passed public
6/6, validation 6/6 and hidden 28/28, all scratch entries were accepted and
re-ran clean in the gate sandbox, holdout19–24 each scored **100/100** through
the router, and canonical promotion produced v7 for all six tools.

| item | value |
|---|---|
| stage | `six-domain-adapter` |
| adapter | `byjameson/atom-zero-1.5b + six-domain-adapter-v26` |
| adapter bundle SHA | `f4eb86e8038c6a44a5a2e24f6e8462333683af1b7d88bf6ab41f00271568cfe5` |
| training | init + KL ref five-domain adapter, 500 steps, rank 32/alpha 64, lr 4e-5, KL beta 0.2, seed 56, 4-bit |
| final train loss | 0.0268 |
| train mix | `data/tool_adapter_v26_sixdomain/train_mix.jsonl`, 750 rows, SHA `b05146c517d0ab7e3d2039ca5cff2783524357c5c9d310c27789144476d02047` |
| holdout24 | 100 rows, SHA `c95a624d...`, frozen before the loop |
| factorial discovery | 20 rows, SHA `070e81f4...` |
| loop record | `research/results/skill_v26_sixdomain_loop.json` |
| gate record | `research/results/skill_v26_sixdomain_gate.json` |
| final product record | `research/results/product_route_gate_sixdomain_final.json` |

## Acceptance criteria

| # | criterion | result |
|---|---|---|
| 1 | one adapter proposes factorial and the five earlier tools | pass, one `_load`, one attempt each |
| 2 | public 6/6, validation 6/6, hidden 28/28 per proposal | pass, all six |
| 3 | scratch `sext_*` entries accepted, stage matches, gate sandbox re-run | pass, 6/6 + 6/6 + 28/28 each |
| 4 | holdout19–24 100/100 each | pass, all six 100/100 |
| 5 | data integrity, train-mix composition/leakage, adapter bundle hash | pass |
| 6 | locale-independent date code (`tr_TR.UTF-8` probe) | pass, `Sunday` |
| 7 | holdout17–23 100/100 through the router | pass |
| 8 | v25 arithmetic/date/probes/router non-regression | pass, 100/100, 100/100, 10/10 `None`, 29/29 |
| 9 | chat holdout14 over-routing | pass, **0/40** |
| 10 | canonical promotion, packaged route, full tests | pass (see below) |

## Proposal results

Each domain was accepted on the first attempt.

| domain | function | public | validation | hidden | holdout |
|---|---|---|---|---|---|
| time | `add_minutes` | 6/6 | 6/6 | 28/28 | holdout19 100/100 |
| date | `weekday_of` | 6/6 | 6/6 | 28/28 | holdout20 100/100 |
| gcd | `gcd` | 6/6 | 6/6 | 28/28 | holdout21 100/100 |
| collatz | `collatz_steps` | 6/6 | 6/6 | 28/28 | holdout22 100/100 |
| fibonacci | `fib` | 6/6 | 6/6 | 28/28 | holdout23 100/100 |
| factorial | `factorial` | 6/6 | 6/6 | 28/28 | holdout24 100/100 |

The factorial hidden set is drawn from 201–300 and is disjoint from holdout24,
factorial discovery **and** the six-domain training mix. The proposal prompt
examples are 4!, 5! and 6!, none of which are holdout rows. Holdout24 includes
`0!`, large values up to 197!, and values absent from training, so 100/100 is
not explained by memorised training values.

## Canonical registry and package

Promotion from `data/tool_registry_sixdomain` to `data/tool_registry` wrote
version **7** for all six tools, stage `six-domain-adapter`, and archived the
previous version 6 entries as `*_fivedomain`. `sync_accepted_tools.py` packaged
the six v7 tools into `src/atomzero/accepted_tools.json` (archives skipped).

| tool | version | code SHA-256 |
|---|---|---|
| `time_add_minutes` | 7 | `f97bfab952493161023b543ae43ba39c53a6e0ae4062c0376a11c1f8726cf216` |
| `date_weekday` | 7 | `1ee9ff1c200ca11544ad888f63b702a66f9451c3ed5ce5b9fdfd3f643cf044b3` |
| `gcd_integer` | 7 | `998e42bdd5479ae92f35d20cc9021d3b11e5c3f604cb0221d3cc886665a9f5ae` |
| `collatz_integer` | 7 | `d774cbbfef5d3aa9da6198087534c58e1a8e9d28d158b1560e8be3e9b75744c0` |
| `fibonacci_integer` | 7 | `1caa106d83e694811d437838eeea8da5b1ecf4cc12bd49cec3927a52d66eb067` |
| `factorial_integer` | 7 | `8caa44ba8f3214f2a02c9d0d9bb5776fb2f05cfd48846dbdcd0a5fa06ef2d6ab` |

The gate compared these hashes against the accepted loop attempts and re-ran
all six codes in the sandbox; the packaged route passed holdout17/18 plus
19–24 at 100/100 direct and 100/100 routed.

## Final product gate

`research/final_sixdomain_product_gate.py` with `--require-stage
six-domain-adapter --require-version 7`:

- tools: all six, version 7
- holdout17, 19 (time), 18, 20 (date), 21 (gcd), 22 (collatz), 23
  (fibonacci), 24 (factorial): **100/100 direct and 100/100 routed** each
- chat14 over-routing: **0/40**
- v25: arithmetic 100/100, date 100/100, probes 10/10, router 29/29
- holdout24 and factorial discovery hashes/rows matched the manifest

## Regression and tests

- Earlier domains replayed 60 rows each (300 total) with KL to the five-domain
  adapter; all five earlier holdouts remain 100/100.
- New six-domain tests cover data integrity/reproducibility, loop wiring with a
  fake generator, promotion/archival/sync, and the packaged factorial route
  (`0!`, `250!`, negatives unhandled).
- Full test suite result is recorded in the commit that follows this document.

## Limitations

- Six curated domains only; this is not general intelligence or autonomous
  self-improvement. The adapter is teacher-assisted and initialized from the
  five-domain adapter.
- Hidden/public/validation tests are small curated sets; holdout24 is fresh but
  finite.
- No new Atom Zero release follows automatically from this pass. A release still
  requires the separate fresh chat/safety release gate and publishing.
