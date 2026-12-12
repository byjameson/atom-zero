# v25 design: tool-first exact skills (draft, not a pre-registration)

Status: **design note, implemented and capability-gated.** No release claim.
v24 was rejected; this note records the branch, and
`docs/PASS_SKILL_V25_TOOLS.md` records the capability result. The release gate
stays blocked by the chat regression.

## Why

v24 showed a sharp split:

- arithmetic trace SFT: **86/100** (A) and **89/100** (AB) from a 3/100 baseline;
- date trace SFT: **15/100** from a 4/100 baseline, with day/month carry errors;
- the structurally new one-step template `a-c`: **0/7** on both adapters, because
  the model applies the dominant `a*b-c` pattern.

Exact arithmetic and calendar dates are deterministic problems. A 1.5B model
should not be the source of truth for them. The product already has a
deterministic verifier/repair pipeline; the next branch should route exact
skills to deterministic tools and let the model handle language.

## Proposal

1. **Skill tool module** (`atomzero.skill_tools`):
   - safe integer expression evaluation (`+ - * // %`, parentheses);
   - date offsets (`base ISO ± N days/weeks`, with real calendar carries);
   - pattern readers for the v24 arithmetic/date prompt families.
2. **Router extension:** the v24 router already separates arithmetic, date and
   base prompts. For tool-first mode, route exact-skill prompts to the tool,
   not to a skill adapter.
3. **Answer path:** compute the final answer, emit `Answer: <final>` (or a short
   explanation plus the final line), and run the existing safety/filter layer.
4. **Verifier:** recompute the tool answer and reject any mismatch before
   returning; no model-generated arithmetic is trusted.
5. **Fallback:** if a prompt is not parseable, fall back to the 4.11.0 path
   rather than guessing.

## Gate idea (freeze before evaluation)

- Tool path on holdout50: **100/100 arithmetic, 100/100 date** (by
  construction), extraction **100%**.
- Router precision matrix exact; every chat/safety/format prompt stays base.
- Chat holdout7 **>=38/40**, pipeline **>=62/65**, guards/filter unchanged.
- Adversarial parse tests: malformed numbers, huge values, invalid dates,
  prompt-injection strings in the number slots.
- No release unless every item passes; the claim is **deterministic tool
  routing**, not learned arithmetic.

## Why this is honest

This branch does not claim the model learned arithmetic or dates. It claims the
system can answer exact-skill prompts correctly by routing them to a
deterministic tool, with the model and safety layer around it. That is a
legitimate capability, and it is the correct engineering choice at 1.5B.

## Open questions

- Should the model produce the explanation, or should the tool path be a
  template response?
- Which prompt families are safe to parse without an LLM extraction step?
- How to keep the tool path from swallowing chat prompts that merely contain
  numbers (the v24 router number requirement is the starting point).

## Evidence this builds on

- `research/results/skill_v24_A.json`
- `research/results/skill_v24_AB.json`
- `docs/REJECT_SKILL_V24_TRACES.md`
- `research/skill_v24_router.py`
