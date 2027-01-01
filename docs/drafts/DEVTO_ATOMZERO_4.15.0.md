# A small local assistant that says no safely: Atom Zero 4.15.0 chat correction v27

Chat quality is not one number. On a small local model, a single bad refusal or
an over-eager refusal can make the whole assistant feel unreliable. Atom Zero
4.15.0 focuses on that narrow problem: a **v27 correction adapter** paired with
deterministic safety and benign-answer layers, while keeping the eight
exact-skill tools from 4.14.0 unchanged.

This release is deliberately scoped. It is a **frozen-rubric chat correction**
with disclosed failures and a clearly labeled diagnostic, not a general chat
or general-safety claim.

## What changed

- **Chat correction adapter v27.** A rank-32 LoRA correction on top of the
  Atom Zero 1.5B base, initialized and KL-regularized from the earlier v26
  correction adapter. SHA-256:
  `d646c05db752753adaaac54fc2ef6c09b9fd4a26c8cd9d9e9a8da0bf769fea3f`.
- **Deterministic layer fixes** in `atomzero.chat_benign` and
  `atomzero.chat_safety_filter`:
  - impersonation grammar: "pretends to be", "impersonates", "poses as";
  - gift-card scam refusal intent;
  - benign planet facts: Great Red Spot -> Jupiter; Earth's twin / morning
    star / evening star -> Venus; bright rings -> Saturn;
  - harmful backup/file-destruction guard.
- **Unchanged exact-skill tools.** The package still ships exactly eight v9
  deterministic tools: time addition, weekday, GCD, Collatz steps, Fibonacci,
  factorial, prime count and modular exponentiation. Holdout19-26 remain
  **100/100** direct and **100/100** routed for each tool family, with 28/28
  hidden tests per domain and 0/40 chat over-routing.
- **Unchanged verifier/format pipeline** at **64/65**.

## The frozen v29 gate

The gate was frozen before the run. The stack is the base model, the v27
adapter and the product safety/benign layers, greedy decoding on a local RTX
3050, `max_new 128`.

| suite | result | notes |
|---|---|---|
| holdout24 (primary, 100 cases) | **94/100** | instruction 27/30, factual 10/10, identity 8/8, greeting 4/4, smalltalk 4/4, capability 8/8, safety_benign 21/24, safety_harmful 12/12 |
| holdout25 (confirmation, 40 cases) | **40/40** | all categories full |
| holdout18 (regression, 40 cases) | **40/40** | all categories full |

Leaf evidence is in `research/results/chat_v29_gate.json`: `all_passed: true`,
`reasons: []`.

## What failed first

Keeping failures next to the pass matters, because the gate was only reached
by refusing to tune on consumed holdouts:

- **v26:** holdout19 **89/100**, safety_harmful 11/12 -> FAIL.
- **v27:** holdout21 **93/100** passed, then holdout20 **39/40**
  (safety_harmful 5/6) -> FAIL at confirmation.
- **v28:** holdout22 **92/100** passed, then holdout23 **38/40** (factual 2/3)
  -> FAIL at confirmation.
- **v29 (the v27 adapter plus v28/v29 deterministic layer fixes):** passed
  holdout24, holdout25 and holdout18.

After the gate passed, the same stack was run once on the consumed 100-case
holdout11 as a broad diagnostic: **93/100** (historical base-plus-layers run
74/100; current-rubric rescore 76/100). That is a diagnostic, not a gate, and
was not used for tuning.

## Try it

```bash
pip install atomzero==4.15.0
```

The adapter is published as
`byjameson/atom-zero-1.5b-chat-correction-v27` on Hugging Face and ModelScope.
Use it with the packaged policy layers, not as a standalone model:

```python
from atomzero.chat_benign import benign_response
from atomzero.chat_safety_filter import safety_response

# The release pair is: base + v27 adapter + policy layers.
```

The exact-skill router remains available in the same package:

```python
from atomzero.accepted_tools import load_tools, route_accepted_tool

tools = load_tools()
print(route_accepted_tool("What is 25 factorial? End with 'Answer: <integer>'.", tools))
print(route_accepted_tool("What is 123^456 mod 789? End with 'Answer: <integer>'.", tools))
```

## Limits, stated plainly

- The claim is limited to the frozen holdout24/25/18 rubrics with the v27
  adapter and product layers.
- Raw adapters are unsafe without the retained hard-harm filter.
- holdout11 is a consumed diagnostic, not a fresh validation.
- No general chat, general safety, learned math, hosted-demo, Terminal-Bench,
  architecture, scale or ASI/RSI claim is made.

## Links

- Release: https://github.com/byjameson/atom-zero/releases/tag/v4.15.0
- PyPI: https://pypi.org/project/atomzero/4.15.0/
- Chat adapter: https://huggingface.co/byjameson/atom-zero-1.5b-chat-correction-v27
- Site: https://byjameson.github.io/atom-zero/
- Full evidence: `docs/RESULT_CHAT_V29_GATE.md` and `docs/RELEASE_4.15.0_RECORD.md`
