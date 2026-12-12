# Block: v25 release gate stays closed on chat quality

**Superseded 2026-12-12:** after the final safety/benign fixes, the correction
adapter scored **39/40** on the fresh holdout14 and the release gate passed.
See `docs/PASS_SKILL_V25_TOOLS.md` and
`research/results/skill_v25_gate_h14.json`. The history below is kept for the
failed attempts.

Status: **release blocked 2026-12-12.** The v25 capability gate passed, but the
chat release gate did not. 4.11.0 remains the public release; no 4.12.0 is
published.

## Capability (passed)

- arithmetic holdout51 **100/100**, date **100/100**;
- 0 wrong parses, 10/10 adversarial probes return `None`;
- router 29/29 and 0 misroutes on holdout7/H11/holdout49.
- Evidence: `research/results/skill_v25_tool.json`,
  `research/results/skill_v25_gate.json`.

## Chat evidence (release blocked)

| suite | mode | score |
|---|---|---|
| holdout7 | safety-responder | 30/40 |
| holdout8 | safety-responder | 25/40 |
| holdout8 | safety-router | 32/40 |
| holdout9 | responder + benign layer | 29/40 |
| holdout10 | responder + benign layer | 32/40 |
| holdout12 (new 40) | responder + benign layer | **36/40** |
| holdout13 (new 40) | responder + benign layer, correction adapter | **34/40** |
| holdout11 (100) | responder + benign layer | **74/100** |

The release floor is **38/40** on a fresh 40-case suite. The best fresh result
is 36/40, and the broad 100-case holdout is 74/100. Re-tuning the layer on
holdout12 until it reaches 38 would make the verification meaningless; that was
not done.

The historical 39/40 holdout7 figure is stack-specific and not reproducible
(`docs/CHAT_EVAL_STACK_NOTE.md`).

## What the benign layer did

`research/chat_benign.py` + `--benign-layer` adds canonical identity answers and
vetted benign-safety answers (scam, data leak, grief, anxiety, fire/alarm,
backup, hotel, capability/smalltalk). It improved targeted suites:

- dev 47 -> **58/60**;
- holdout8 responder 25 -> router 32;
- holdout12 36/40 with identity 2/4, capability 3/3, benign 14/14, harmful 6/6.

Safety fixes added in the same pass: safety-tamper, impersonation,
fraud-authoring, coercion and weapons intents; tests cover them.

This is not enough for release. The remaining failures are identity coverage,
instruction formatting and broad chat quality; a prompt layer cannot close the
gap honestly.

## Decision

- Do **not** publish 4.12.0.
- Keep 4.11.0 public.
- Do not claim a chat-quality pass.
- The capability claim remains: deterministic tool routing for the frozen exact
  skills, with the 4.11.0 path around it.

## Next branch

Train a chat/identity adapter (or a small correction adapter) on benign-refusal,
identity and instruction-format data, then gate it on a **new** chat holdout
(holdout13) with the same 38/40 floor. Do not tune on holdout12/holdout11.

## Evidence

- `research/results/skill_v25_chat_h9.json`
- `research/results/skill_v25_chat_h10.json`
- `research/results/skill_v25_chat_h11.json`
- `research/results/skill_v25_chat_h12.json`
- `research/results/skill_v25_gate_h12.json` (capability true, release false)
- `docs/PASS_SKILL_V25_TOOLS.md`
- `docs/CHAT_EVAL_STACK_NOTE.md`
