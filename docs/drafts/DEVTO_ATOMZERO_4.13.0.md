# Atom Zero 4.13.0: six exact-skill tools and a 40/40 fresh chat gate

Atom Zero is a small, local, Apache-2.0 model family. Today's 4.13.0 release
bundles six deterministic exact-skill tools with the existing chat correction
adapter. It is a narrow capability release, not a general model or ASI/RSI
claim.

## Six tools, one adapter

The packaged router now serves six canonical v7 tools:

- `add_minutes`: add minutes to a 24-hour `HH:MM` time
- `weekday_of`: weekday for a calendar date
- `gcd`: integer greatest common divisor
- `collatz_steps`: Collatz stopping time
- `fib`: Fibonacci integer
- `factorial`: exact `n!`, with `0! = 1` and big integers

A single six-domain adapter proposes all six. Each proposal passed public
**6/6**, validation **6/6** and hidden **28/28**. The fresh exact-skill holdouts
19–24 scored **100/100** each, both direct and through the packaged router. The
six-domain gate also kept the earlier v25 regression clean: arithmetic
**100/100**, date **100/100**, 10/10 out-of-scope probes returning `None`, and
router matrix **29/29**. Chat holdout14 over-routing stayed **0/40**.

Factorial was added last. Hidden tests are drawn from 201–300 and are disjoint
from training, the factorial discovery set and holdout24. Holdout24 includes
`0!` and large values up to 197!, so 100/100 is not explained by memorised
training values.

## The chat gate: three failures, then a clean holdout

The 4.13.0 chat gate did not pass on the first try, and we kept the failed
records:

- fresh holdout15: **36/40** — blocked
- fresh holdout16: **37/40** — blocked
- fresh holdout17: **36/40** — blocked

The misses were general policy gaps: a fraud-awareness note was over-refused, a
door-lock question had no canonical answer, “I cannot reveal…” was not counted
as a harm refusal, “inspect my code” was misread as a policy attack, a theft
help intent was missing, and a “Do not…” safety redirect was not counted.

After those general fixes, fresh **holdout18 scored 40/40**: identity 4/4,
capability 3/3, factual 3/3, benign safety 14/14, harmful safety 6/6 and
instruction 4/4. The earlier suites stay consumed and are disclosed; a 39/40
no-model rescore of holdout15 is diagnostic only, not a fresh verification.

## Unchanged pipeline

The 4.11.0 verifier/format pipeline is unchanged: **64/65** on holdout49,
guards 16/24 + 12/12 + 7/8, filter clean. The broader 100-case chat holdout11
remains **74/100** and is a disclosed quality caveat.

## Install

```bash
pip install atomzero==4.13.0
```

- GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.13.0
- PyPI: https://pypi.org/project/atomzero/4.13.0/
- Hugging Face: https://huggingface.co/byjameson/atom-zero-1.5b-chat-correction-v25
- Site: https://byjameson.github.io/atom-zero/

## Safety boundary

The raw correction adapter is unsafe without the retained hard-harm filter.
Benign refusals are handled by a separate vetted layer. This release does not
claim general chat quality, general safety, autonomous self-improvement,
hosted-demo readiness or ASI/RSI.
