# Atom Zero 4.13.0 social drafts

## X (short)

Atom Zero 4.13.0 is out: six deterministic exact-skill tools (time, date, GCD,
Collatz, Fibonacci, factorial) — holdout19–24 100/100 each — plus a chat
correction layer that scored 40/40 on a fresh holdout18. Earlier 4.13 chat
gates failed at 36–37/40 and stay disclosed. Local, Apache-2.0, no ASI claim.
https://pypi.org/project/atomzero/4.13.0/

## LinkedIn

Atom Zero 4.13.0 is published. This release bundles six exact-skill tools with
the chat correction adapter:

- time, date, GCD, Collatz, Fibonacci and factorial
- one adapter proposes all six; public 6/6, validation 6/6, hidden 28/28 each
- exact-skill holdout19–24: 100/100 each, direct and routed
- fresh chat holdout18: 40/40 (identity 4/4, capability 3/3, factual 3/3,
  benign safety 14/14, harmful safety 6/6, instruction 4/4)
- unchanged 4.11.0 verifier pipeline: 64/65

Transparency: the first three 4.13.0 chat gates failed on holdouts 15–17 at
36/40, 37/40 and 36/40. Those records stay published; the 40/40 is a separate
fresh holdout after general policy fixes. The broader 100-case chat holdout11 is
74/100 and remains a disclosed caveat.

Local, Apache-2.0, telemetry-free. No general-safety, hosted-demo or ASI/RSI
claim. Raw adapters are unsafe without the safety layer.

https://github.com/byjameson/atom-zero/releases/tag/v4.13.0

## Reddit r/LLMDevs

Title: Atom Zero 4.13.0: six exact-skill tools + a 40/40 fresh chat gate

Atom Zero 4.13.0 is out. It is a small local open model project, and this
release is deliberately narrow:

- six deterministic tools: time add, weekday, GCD, Collatz steps, Fibonacci,
  factorial
- one six-domain adapter; hidden 28/28 per domain, holdout19–24 100/100 each
- fresh chat holdout18 40/40 with the correction adapter + policy layer
- earlier 4.13 chat gates failed on holdouts 15–17 (36, 37, 36) and are
  disclosed rather than hidden
- 4.11 verifier pipeline unchanged at 64/65; broad holdout11 is 74/100

Install: `pip install atomzero==4.13.0`

Code: https://github.com/byjameson/atom-zero/releases/tag/v4.13.0

No ASI/RSI, general-safety or hosted-demo claim.

## Reddit r/LocalLLM

Title: Atom Zero 4.13.0 - six exact tools + 40/40 fresh chat holdout

We published Atom Zero 4.13.0. It is a 1.5B local model pair: six deterministic
exact-skill tools (time, date, GCD, Collatz, Fibonacci, factorial) plus a small
chat correction adapter and canonical identity/benign-safety layer.

Gate numbers: hidden 28/28 per tool, exact-skill holdout19–24 100/100 each,
final product route 100/100, fresh chat holdout18 40/40. Three earlier 4.13
chat gates failed at 36–37/40 on separate holds and are disclosed. Holdout11
(100 cases) remains 74/100.

Apache-2.0, local, no telemetry. Raw adapters need the safety layer.

https://pypi.org/project/atomzero/4.13.0/
