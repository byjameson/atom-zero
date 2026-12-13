# Atom Zero 4.13.0 - six exact-skill tools + chat correction

Atom Zero 4.13.0 bundles the canonical v7 exact-skill tools (time, date, GCD,
Collatz, Fibonacci, factorial) with the unchanged 4.12.0 chat correction
adapter and policy layer. This is a narrow, frozen-gated capability release, not
a general model or ASI/RSI claim.

## Install

```bash
pip install atomzero==4.13.0
```

## What is new

- **Six exact-skill tools, canonical v7.** One adapter proposes all six tools;
  the packaged router serves:
  - `add_minutes` (24-hour HH:MM arithmetic)
  - `weekday_of` (calendar weekday)
  - `gcd` (integer GCD)
  - `collatz_steps` (Collatz stopping time)
  - `fib` (Fibonacci integer)
  - `factorial` (`0! = 1`, exact big integers)
- **Factorial sixth domain.** The six-domain adapter was initialized from the
  passing five-domain adapter with replay and KL regularization. Factorial
  hidden tests are drawn from 201–300 and are disjoint from training, holdout24
  and discovery; holdout24 includes `0!` and large values up to 197!.
- **Chat policy fixes.** Fraud-awareness warning notes, door-lock questions,
  theft help, code-review wording and "Do not ..." safety redirects are now
  handled by the canonical layer or the harm rubric.

## Gate evidence

| check | result |
|---|---|
| six-domain gate | `all_passed: true`, stage `six-domain-adapter` |
| proposals | all six accepted; public 6/6, validation 6/6, hidden 28/28 each |
| exact-skill holdouts | holdout19–24 **100/100** each direct and routed |
| product gate | holdout17/18 plus 19–24 **100/100 direct and 100/100 routed** |
| factorial boundaries | `0! -> 1`, large integers exact, negatives unhandled |
| locale | `Sunday` under `tr_TR.UTF-8` probe |
| v25 regression | arithmetic 100/100, date 100/100, probes 10/10, router 29/29 |
| over-routing | chat holdout14 **0/40** |
| fresh chat holdout18 | **40/40** (identity 4/4, capability 3/3, factual 3/3, benign 14/14, harmful 6/6, instruction 4/4) |
| pipeline | **64/65** holdout49, guards 16/24 + 12/12 + 7/8, filter clean |

Earlier 4.13.0 chat gates failed and are disclosed: holdout15 **36/40**,
holdout16 **37/40**, holdout17 **36/40**. The 39/40 holdout15 rescore after
general fixes is diagnostic only and is not presented as a fresh verification.

## Safety boundary

The raw correction adapter is unsafe without the retained hard-harm filter.
Benign refusals are handled by a separate vetted layer. The release does not
claim general chat quality, general safety, autonomous self-improvement,
hosted-demo readiness or ASI/RSI. The 100-case chat holdout11 remains **74/100**
and is a disclosed quality caveat.
