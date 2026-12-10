# Atom Zero 4.5.0 plan — chat identity (identity-only)

Status: **released 2026-12-09 on PyPI, GitHub, Hugging Face and ModelScope.**
The safety-router leg failed its frozen independent gate, so 4.5 shipped
**identity-only** and the router stays research. This is not a
continual-learning, general-safety or ASI/RSI claim.

## Why this scope

- 4.4.0 shipped the code LoRA and the 572-case scale/live gates.
- Continual-learning attempts are not promotable: update6 did not replicate,
  repair and JSON objectives failed their gates.
- Chat has a real, measurable identity problem: the 1.5B bridge answers as
  Anthropic/Claude/Alibaba/Qwen. The identity adapter fixes that.
- The embedding safety router passed authored holdouts 5-6, but an independent
  audit found their harmful prompts were close to training examples and the
  guard had false positives/negatives. On the fresh holdout7 it scored
  **31/40** with benign **14/14** but harmful **3/6** against the base's 5/6;
  the frozen gate failed. It is not shipping.

## Scope

In scope:

1. Publish the identity adapter that makes the 1.5B chat model answer as
   **Atom Zero / Gökhan Çava** instead of Anthropic/Claude/Alibaba.
2. Add an HF chat entry point that loads base + optional adapter
   (`atomzero-chat`).
3. Document the model-only trade-offs honestly: identity improves, but overall
   chat and safety do not consistently improve.

Out of scope:

- The safety router (research only; see `docs/CHAT_SAFETY_ROUTER.md`).
- Any continual-learning/ASI/RSI claim.
- Replacing the code expert or the 300M chat/copy tier.
- A hosted demo. No demo is advertised.

## Gates

Before publish:

1. `tests` green; packaging build/install smoke.
2. Adapter identity: >= 3/4 on the fresh holdouts and 6/6 on holdout1.
3. Adapter card states it is a chat identity adapter, not a code expert, and
   reports the model-only safety regressions.
4. No safety-router claim; the router is absent from the package and CLI.
5. No 63M demo link; DEMO_POLICY remains in force.

## Artifacts

- adapter: `tmp/chat_identity_v3/adapter` (publish as
  `byjameson/atom-zero-1.5b-chat-identity-lora`);
- package: version `4.5.0`, `atomzero-chat` HF CLI, docs, changelog;
- evidence: `docs/CHAT_QUALITY.md`, `docs/PREREG_ROUTER_V4.md`,
  `research/results/chat_holdout7_compare.json` (router rejection).

## Release steps (human-gated)

1. Green CI and local full test run.
2. Build wheel/sdist; install smoke.
3. Upload the adapter to HF/ModelScope.
4. PyPI + GitHub release.
5. dev.to/X/LinkedIn posts; no Reddit (account retired); Medium only if unrestricted.
6. Update profiles/model cards/links; never claim ASI/RSI, a hosted demo or a
   safety-router release.

No step runs automatically from this plan.
