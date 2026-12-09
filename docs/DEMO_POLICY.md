# Demo policy

## Current state

- **No hosted demo is currently advertised.**
- The old **63M ModelScope Studio** demo is **retired** because it does not
  represent current model quality.
- The current quality tier is the **1.5B code LoRA v2** (code repair) and the
  **300M routed tier** (chat/copy). Run them locally; see the README tiers.

## Why the 63M demo was removed

The 63M checkpoint is a useful historical/educational research artifact, but
its answers are far below the 150M/300M/1.5B tiers. Keeping it as the public
"live demo" made the project look worse than its current models and was
misleading. A demo is a product claim, not a research log.

## Rules for any future demo

1. Serve the **current** model version, or label the demo prominently with the
   exact older checkpoint.
2. State the corpus and scope (for example, "synthetic sample corpus, document
   QA only").
3. Keep the safety layer/filters in the loop.
4. Do not call a small research checkpoint the "current model".
5. Link the demo from the README only after the model passes the release gates.

## Historical links

Old release notes and versioned articles may still contain the retired Studio
URL. They are historical records, not current recommendations. The repo's
current README, model cards, project overview, reviewer kit and package
metadata no longer advertise it.

## Operational note

On 2026-12-09 the external ModelScope Studio was set to **Stopped**, switched
to **Private**, and renamed **“Retired: Atom Zero 63M research demo”**. The
public link no longer serves the demo. Full deletion remains an owner decision;
the page can be permanently deleted from the ModelScope settings UI.
