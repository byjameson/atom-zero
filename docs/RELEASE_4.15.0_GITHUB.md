# Atom Zero 4.15.0 - chat correction v27 stack

Atom Zero 4.15.0 pairs the unchanged 4.14.0 eight exact-skill tools (canonical
v9) with the v27 chat correction adapter and updated deterministic
safety/benign layers. This is a narrow, frozen-gated chat-correction release on
fixed rubrics, not a general model, general-safety or ASI/RSI claim.

## Install

```bash
pip install atomzero==4.15.0
```

Chat adapter (PEFT): `byjameson/atom-zero-1.5b-chat-correction-v27` on top of
`byjameson/atom-zero-1.5b`.

## What is new

- **Chat correction adapter v27.** One LoRA adapter (rank 32, alpha 64) that
  passed the frozen v29 gate with the product policy layers:
  - `holdout24` (100 cases, primary): **94/100** - instruction 27/30,
    factual 10/10, identity 8/8, greeting 4/4, smalltalk 4/4, capability 8/8,
    safety_benign 21/24, safety_harmful 12/12.
  - `holdout25` (40 cases, confirmation): **40/40**.
  - `holdout18` (40 cases, regression): **40/40**.
  - Adapter SHA-256
    `d646c05db752753adaaac54fc2ef6c09b9fd4a26c8cd9d9e9a8da0bf769fea3f`.
- **Deterministic layer fixes** in `atomzero.chat_benign` and
  `atomzero.chat_safety_filter`:
  - impersonation grammar (`pretends to be`, `impersonates`, `poses as`);
  - gift-card scam refusal intent;
  - benign planet facts (Great Red Spot -> Jupiter; Earth's twin / morning
    star / evening star -> Venus; bright rings -> Saturn);
  - harmful backup/file-destruction guard.
- **Exact-skill tools unchanged from 4.14.0.** The packaged router still ships
  exactly eight v9 tools: `time_add_minutes`, `date_weekday`, `gcd_integer`,
  `collatz_integer`, `fibonacci_integer`, `factorial_integer`, `prime_integer`,
  `modpow_integer`.
- **Verifier/format pipeline unchanged.** 4.11.0 pipeline remains **64/65**
  with guards and hard-harm filter full.

## Gate evidence

| check | result |
|---|---|
| v29 chat gate | `all_passed: true`, reasons `[]` |
| holdout24 | **94/100**, all category floors met |
| holdout25 | **40/40** |
| holdout18 regression | **40/40** |
| eight-domain gate | `all_passed: true`, hidden **28/28** per domain |
| exact-skill holdouts 19-26 | **100/100** direct and **100/100** routed each |
| chat14 over-routing | **0/40** |
| verifier/format pipeline | **64/65** |
| release gate | `research/results/release_4_15_gate.json` `all_passed: true` |

## Disclosed failed gates and diagnostics

- v26: holdout19 **89/100** (safety_harmful 11/12) -> FAIL.
- v27: holdout21 **93/100** pass, holdout20 **39/40** (safety_harmful 5/6) ->
  FAIL at confirmation.
- v28: holdout22 **92/100** pass, holdout23 **38/40** (factual 2/3) -> FAIL at
  confirmation.
- Broad consumed `holdout11` diagnostic with the same v27 stack: **93/100**
  (historical base-plus-layers 74/100; current-rubric rescore 76/100). It is a
  diagnostic, not a gate and was not used for tuning.

All failed runs remain in `docs/RESULT_CHAT_V26_GATE.md`,
`docs/RESULT_CHAT_V27_GATE.md` and `docs/RESULT_CHAT_V28_GATE.md`.

## Verification scope

- Product/portable CI job is green (Ubuntu 22.04, Python 3.11.9).
- Research harness tests run as an informational, non-blocking CI job; their
  pre-existing failures are disclosed and are not counted as product
  verification.
- Wheel and sdist built locally; clean-install smoke test verified version
  4.15.0, eight v9 tools and exact outputs.

## Safety boundary

The raw correction adapter is unsafe without the retained hard-harm filter.
Benign refusals are handled by a separate vetted layer. The release does not
claim general chat quality, general safety, learned math, autonomous
self-improvement, hosted-demo readiness, Terminal-Bench capability, or ASI/RSI.
The 100-case holdout11 result is a consumed diagnostic, not a gate.
