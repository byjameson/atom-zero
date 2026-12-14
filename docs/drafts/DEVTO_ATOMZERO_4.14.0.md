# Exact answers, no guessing: eight deterministic tools in a 1.5B local assistant

Small language models are good at language and bad at being calculators. Ask a
1.5B model for `25!` or the weekday of a date and you get a confident number
that is sometimes wrong. For a local assistant that people use for real work,
"sometimes wrong" is the one behavior that breaks trust.

Atom Zero 4.14.0 takes a different route for a narrow set of exact tasks: it
ships **eight deterministic tools** next to the model. When a prompt matches a
tool's frozen grammar, the answer is computed by tested Python code, not
sampled from the model. When it does not match, the prompt falls through to
the normal chat path.

## The eight tools

| Tool | Example prompt | Answer |
|---|---|---|
| time_add_minutes | What time is 21:47 plus 95 minutes? | 23:22 |
| date_weekday | What day of the week is 2026-12-14? | Monday |
| gcd_integer | What is the greatest common divisor of 84 and 126? | 42 |
| collatz_integer | How many Collatz steps does 27 take to reach 1? | 111 |
| fibonacci_integer | What is F(100) where F(0)=0 and F(1)=1? | 354224848179261915075 |
| factorial_integer | What is 25 factorial? | 15511210043330985984000000 |
| prime_integer | How many primes are there up to 10000? | 1229 |
| modpow_integer | What is 123^456 mod 789? | 699 |

These are exact for the shipped grammar: big integers, `0! = 1`, `0^0 = 1`,
prime counting up to one million, and modular exponentiation with a modulus up
to 999,999,999.

## How it is verified

The release is small, so the verification is deliberately boring:

- 28 hidden tests per domain (224 exact assertions).
- 800 frozen holdout prompts (100 per tool family), each run **directly** and
  again through the router: 100/100 both ways for every family.
- A 40-prompt chat probe to check the router does not hijack normal
  conversation: 0/40 over-routing.
- The full package suite: 2742 tests passing.

The tool proposal adapter is research code; the package ships only the
accepted, tested functions, and each one carries a SHA-256 in the registry.

## Try it

```bash
pip install atomzero==4.14.0
```

```python
from importlib.resources import files
from atomzero.accepted_tools import load_tools, route_accepted_tool

tools = load_tools(files("atomzero") / "accepted_tools.json")

for q in [
    "What is 25 factorial? End with 'Answer: <integer>'.",
    "What is 123^456 mod 789? End with 'Answer: <integer>'.",
    "How many primes are there up to 10000? End with 'Answer: <integer>'.",
]:
    result = route_accepted_tool(q, tools)
    print(result["kind"], "->", result["answer"])
```

```text
factorial_integer -> Answer: 15511210043330985984000000
modpow_integer -> Answer: 699
prime_integer -> Answer: 1229
```

## What people can use it for

- **Scheduling helpers**: add minutes to a clock time and get `HH:MM` without
  off-by-one errors.
- **Date checks**: weekday lookups for planners, logs and test fixtures.
- **Fraction reduction**: GCD before simplifying ratios.
- **Teaching demos**: Collatz step counts, Fibonacci and factorial growth,
  prime counting, and modular exponentiation for introductory cryptography.
- **Data cleaning**: exact integer results that can be asserted in tests
  instead of parsed from free text.

## Limits, stated plainly

- This is exact routing for eight frozen prompt families, not general math.
  Rephrase outside the grammar and the request goes to the chat model.
- The chat path is unchanged from 4.13.0 and is evaluated separately; the
  broad 100-case chat holdout is 74/100 and disclosed as a quality caveat.
- The raw adapters are unsafe without the retained safety layer.
- No Terminal-Bench, general-capability or ASI/RSI claim is made here.

## Links

- Release: https://github.com/byjameson/atom-zero/releases/tag/v4.14.0
- PyPI: https://pypi.org/project/atomzero/4.14.0/
- Model cards: https://huggingface.co/byjameson/atom-zero-1.5b-chat-correction-v25
- Site: https://byjameson.github.io/atom-zero/

If you try the tools, the useful feedback is a prompt that should have matched
but did not, or a matched prompt that produced a wrong answer. Those are the
cases worth filing.
