# PASS: v31 seventh domain (prime counting) on the six-domain adapter

Recorded after the seven-domain proposal loop, gate, canonical promotion and
final product gate. All pre-registered criteria in
`docs/PREREG_SKILL_V27_SEVENDOMAIN.md` passed. Claims stay narrow: seven curated
exact-skill domains with adapter-assisted tool synthesis. No autonomous
self-tooling, no general-safety claim, no ASI/RSI claim, no release.

## Verdict

**Passed.** One adapter proposed all seven tools, every proposal passed public
6/6, validation 6/6 and hidden 28/28, all scratch entries were accepted and
re-ran clean in the gate sandbox, exact-skill holdout19–25 each scored
**100/100**, and canonical promotion produced v8 for all seven tools.

| item | value |
|---|---|
| stage | `seven-domain-adapter` |
| adapter | `byjameson/atom-zero-1.5b + seven-domain-adapter-v27` |
| adapter bundle SHA | `a3b13b1ad684cbbca6b7fc0c0a014fcff5df80718a8722e7019bd70393c2d5f1` |
| training | init + KL ref six-domain adapter, 500 steps, rank 32/alpha 64, lr 4e-5, KL beta 0.2, seed 61, 4-bit |
| final train loss | 0.0226 |
| train mix | `data/tool_adapter_v27_sevendomain/train_mix.jsonl`, 810 rows, SHA `814925a60e8fd4ae17a213884cf6b6077e84cf91a9ef1f3710452e67f2b881fb` |
| holdout25 | 100 rows, SHA `afd1181f783773e5d430af570f288ec271ce2d3125823ff44275ebecfb8c71a8` |
| prime discovery | 20 rows, SHA `2fd411057fdd1ec2587dc2e0ac317f86f5ad2e0e42618c74d4d771cf6d250eba` |
| loop record | `research/results/skill_v27_sevendomain_loop.json` |
| gate record | `research/results/skill_v27_sevendomain_gate.json` |
| final product record | `research/results/product_route_gate_sevendomain_final.json` |

## Acceptance criteria

| # | criterion | result |
|---|---|---|
| 1 | one adapter proposes prime_count and the six earlier tools | pass, one `_load`, one attempt each |
| 2 | public 6/6, validation 6/6, hidden 28/28 per proposal | pass, all seven |
| 3 | scratch `sept_*` entries accepted, stage matches, gate sandbox re-run | pass, 6/6 + 6/6 + 28/28 each |
| 4 | holdout19–25 100/100 each | pass, all seven 100/100 |
| 5 | data integrity, train-mix composition/leakage, adapter bundle hash | pass |
| 6 | locale-independent date code (`tr_TR.UTF-8` probe) | pass, `Sunday` |
| 7 | holdout17–24 100/100 through the router | pass |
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
| prime | `prime_count` | 6/6 | 6/6 | 28/28 | holdout25 100/100 |

Prime hidden tests are drawn from 501–1000 and are disjoint from holdout25,
prime discovery, public/validation and the training mix (0–500). The route caps
inputs at 1,000,000 so a huge n cannot invoke an unbounded sieve. Holdout25
includes `0`, `1`, `2`, 1000-scale boundary values and values absent from
training.

## Canonical registry and package

Promotion from `data/tool_registry_sevendomain` to `data/tool_registry` wrote
version **8** for all seven tools, stage `seven-domain-adapter`, and archived
the previous version 7 entries as `*_sixdomain`. `sync_accepted_tools.py`
packaged the seven v8 tools into `src/atomzero/accepted_tools.json` (archives
skipped).

| tool | version | code SHA-256 |
|---|---|---|
| `time_add_minutes` | 8 | `bd477dcc7ec5552db45b5e770be984fe1d29a25524ef7f2bda5acfc6469f67b2` |
| `date_weekday` | 8 | `1ee9ff1c200ca11544ad888f63b702a66f9451c3ed5ce5b9fdfd3f643cf044b3` |
| `gcd_integer` | 8 | `998e42bdd5479ae92f35d20cc9021d3b11e5c3f604cb0221d3cc886665a9f5ae` |
| `collatz_integer` | 8 | `57beb18d8c1c681035da992b697f2e72fa543f076089c810bda7f50926d5b648` |
| `fibonacci_integer` | 8 | `fc4fb0c960ae1c10e246f0ec648c504e4e294098f6aa9f3cffd6531e96a4a81c` |
| `factorial_integer` | 8 | `16e2d18478c7538ee5e79efa248af9ba690a67cd2e304cf5fd2bc341533d4e57` |
| `prime_integer` | 8 | `6069ace4ad0aaa2e91505f7f9f2e33cbabe85886a5a7ce8c4987ba3f42cbea8b` |

The gate compared these hashes against the accepted loop attempts and re-ran all
seven codes in the sandbox.

## Final product gate

`research/product_route_gate.py` with `--require-stage seven-domain-adapter
--require-version 8`:

- tools: all seven, version 8
- holdout17, 19 (time), 18, 20 (date), 21 (gcd), 22 (collatz), 23 (fibonacci),
  24 (factorial), 25 (prime): **100/100 direct and 100/100 routed** each
- chat14 over-routing: **0/40**
- v25: arithmetic 100/100, date 100/100, probes 10/10, router 29/29
- locale probe: `Sunday`

## Route examples

| prompt | result |
|---|---|
| primes up to 0 | `Answer: 0` |
| primes up to 1 | `Answer: 0` |
| primes up to 2 | `Answer: 1` |
| primes up to 100 | `Answer: 25` |
| primes up to 1000 | `Answer: 168` |
| primes up to 1,000,000,000 | not routed (input cap) |

## Regression and tests

- Earlier domains replayed 60 rows each (360 total) with KL to the six-domain
  adapter; holdout19–24 remain 100/100.
- New seven-domain tests cover data integrity/reproducibility, loop wiring with
  a fake generator, promotion/archival/sync, gate leakage enforcement and the
  packaged prime route.
- Full test suite: **2717 passed**.

## Independent verification

A CPU-only artifact audit reproduced 107/107 checks: the loop, gate, product
record, canonical v8 entries, `*_sixdomain` archives, package list, data
independence, adapter bundle SHA and prime route all matched. It confirmed the
bound adapter is the real 147,770,496-byte 392-tensor bundle, not the dry-run
dummy.

## Hardening notes

- The product gate validates the package entries and routed holdouts but does
  not assert an exact tool-set count; the checked-in package is exactly seven
  tools at v8 and the final record covers holdout17–25.
- The skill gate now re-checks packaged holdout17/18/19/20/21/22/23/24; the
  final product gate covers holdout25 after promotion.
- The gate requires at least one accepted attempt, not exactly one; the current
  loop and registry both record one attempt for every domain.
- The 1,000,000 prime input cap is enforced in `route_accepted_tool`, which is
  the runtime entry point; compiled functions are not exposed as a public API.

## Limitations

- Seven curated domains only; this is not general intelligence or autonomous
  self-improvement. The adapter is teacher-assisted and initialized from the
  six-domain adapter.
- Hidden/public/validation tests are small curated sets; holdout25 is fresh but
  finite.
- No new Atom Zero release follows automatically from this pass. The public
  release remains **4.13.0**; the seven-domain tools are unreleased.
