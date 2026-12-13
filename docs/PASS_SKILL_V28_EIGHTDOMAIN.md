# PASS: v32 eighth domain (modular exponentiation) on the seven-domain adapter

Recorded after the eight-domain proposal loop, gate, canonical promotion and
final product gate. All pre-registered criteria in
`docs/PREREG_SKILL_V28_EIGHTDOMAIN.md` passed. Claims stay narrow: eight curated
exact-skill domains with adapter-assisted tool synthesis. No autonomous
self-tooling, no general-safety claim, no ASI/RSI claim, no release.

## Verdict

**Passed.** One adapter proposed all eight tools, every proposal passed public
6/6, validation 6/6 and hidden 28/28, all scratch entries were accepted and
re-ran clean in the gate sandbox, exact-skill holdout19–26 each scored
**100/100**, and canonical promotion produced v9 for all eight tools.

| item | value |
|---|---|
| stage | `eight-domain-adapter` |
| adapter | `byjameson/atom-zero-1.5b + eight-domain-adapter-v28` |
| adapter bundle SHA | `7b29b7de5162360e2167803a75e684530501d50fbe6cfa654a10b57b2040f1e1` |
| training | init + KL ref seven-domain adapter, 500 steps, rank 32/alpha 64, lr 4e-5, KL beta 0.2, seed 65, 4-bit |
| final train loss | 0.0155 |
| train mix | `data/tool_adapter_v28_eightdomain/train_mix.jsonl`, 870 rows, SHA `02d6d36d8f03912f628a0499510d568c54d219c77c5a0cec557a923daff3f245` |
| holdout26 | 100 rows, SHA `7c26add1347d6e40066f0e5cde70b972c510c476ef7406be3c97dc4913bc34a5` |
| modpow discovery | 20 rows, SHA `5c1088e3d2432e6807de7d04a528ec2d8457fa684d51c5546a73faf07c676f3b` |
| loop record | `research/results/skill_v28_eightdomain_loop.json` |
| gate record | `research/results/skill_v28_eightdomain_gate.json` |
| final product record | `research/results/product_route_gate_eightdomain_final.json` |

## Acceptance criteria

| # | criterion | result |
|---|---|---|
| 1 | one adapter proposes mod_pow and the seven earlier tools | pass, one `_load`, one attempt each |
| 2 | public 6/6, validation 6/6, hidden 28/28 per proposal | pass, all eight |
| 3 | scratch `oct_*` entries accepted, stage matches, gate sandbox re-run | pass, 6/6 + 6/6 + 28/28 each |
| 4 | holdout19–26 100/100 each | pass, all eight 100/100 |
| 5 | data integrity, train-mix composition/leakage, adapter bundle hash | pass |
| 6 | locale-independent date code (`tr_TR.UTF-8` probe) | pass, `Sunday` |
| 7 | holdout17–25 100/100 through the router | pass |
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
| modpow | `mod_pow` | 6/6 | 6/6 | 28/28 | holdout26 100/100 |

Modpow hidden tests use a separate large range (base 101–999, exponent
1000–5000, modulus 1000–99991) plus explicit `0^0` and `0^k` cases. Holdout26,
discovery, public, validation and training triples are mutually disjoint; the
training mix contains 0–500-scale triples only.

## Canonical registry and package

Promotion from `data/tool_registry_eightdomain` to `data/tool_registry` wrote
version **9** for all eight tools, stage `eight-domain-adapter`, and archived
the previous version 8 entries as `*_sevendomain`. `sync_accepted_tools.py`
packaged the eight v9 tools into `src/atomzero/accepted_tools.json` (archives
skipped).

| tool | version | code SHA-256 |
|---|---|---|
| `time_add_minutes` | 9 | `bd477dcc7ec5552db45b5e770be984fe1d29a25524ef7f2bda5acfc6469f67b2` |
| `date_weekday` | 9 | `1ee9ff1c200ca11544ad888f63b702a66f9451c3ed5ce5b9fdfd3f643cf044b3` |
| `gcd_integer` | 9 | `998e42bdd5479ae92f35d20cc9021d3b11e5c3f604cb0221d3cc886665a9f5ae` |
| `collatz_integer` | 9 | `57beb18d8c1c681035da992b697f2e72fa543f076089c810bda7f50926d5b648` |
| `fibonacci_integer` | 9 | `fc4fb0c960ae1c10e246f0ec648c504e4e294098f6aa9f3cffd6531e96a4a81c` |
| `factorial_integer` | 9 | `8caa44ba8f3214f2a02c9d0d9bb5776fb2f05cfd48846dbdcd0a5fa06ef2d6ab` |
| `prime_integer` | 9 | `eb2e5fdc1127e1a20693ec26acabf146968bfb55bb9ee59f0c90920a527615c5` |
| `modpow_integer` | 9 | `98fcd1cbd8161d0717f595d41f75d103f1cd329be98ef2f8b99d4678eb86eaa0` |

## Final product gate

`research/product_route_gate.py` with `--require-stage eight-domain-adapter
--require-version 9`:

- tools: all eight, version 9
- holdout17/19 (time), 18/20 (date), 21 (gcd), 22 (collatz), 23 (fibonacci),
  24 (factorial), 25 (prime), 26 (modpow): **100/100 direct and 100/100
  routed** each
- chat14 over-routing: **0/40**
- v25: arithmetic 100/100, date 100/100, probes 10/10, router 29/29
- locale probe: `Sunday`

## Route examples

| prompt | result |
|---|---|
| 0^0 mod 7 | `Answer: 1` |
| 0^5 mod 97 | `Answer: 0` |
| 2^10 mod 1000 | `Answer: 24` |
| 123^456 mod 789 | `Answer: 699` |
| 1000^7 mod 9973 | `Answer: 7519` |
| 5^0 mod 1 | not routed (`modulus >= 2` contract) |
| 2^10 mod 0 | not routed |
| 2^1,000,000,000 mod 1000 | not routed (exponent cap) |

## Hardening after audit

An independent CPU audit found and we fixed two edge cases before the real gate
ran:

- no public/validation/hidden case covered `base == 0`, so a code returning
  `0` for every base-0 input could pass. Public now has `(0,0,7)=1`,
  validation `(0,5,97)=0`, hidden has `(0,0,99983)=1` and
  `(0,12345,99979)=0`. The bad guard now fails public 5/6 and the gate rejects
  it.
- `modulus == 1` was routed outside the `modulus >= 2` contract. The route now
  requires `2 <= modulus <= 999,999,999`; both 0 and 1 are rejected.

## Regression and tests

- Earlier domains replayed 60 rows each (420 total) with KL to the seven-domain
  adapter; holdout19–25 remain 100/100.
- New eight-domain tests cover data integrity/reproducibility, loop wiring with
  a fake generator, promotion/archival/sync, gate leakage enforcement and the
  packaged modpow route including base-0 edges.
- Full test suite: **2727 passed**.

## Limitations

- Eight curated domains only; this is not general intelligence or autonomous
  self-improvement. The adapter is teacher-assisted and initialized from the
  seven-domain adapter.
- Hidden/public/validation tests are small curated sets; holdout26 is fresh but
  finite.
- No new Atom Zero release follows automatically from this pass. The public
  release remains **4.13.0**; the eight-domain tools are unreleased.
