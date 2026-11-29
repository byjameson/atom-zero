# Self-feeding data loop (prototype)

Status: **filter/harvest prototype; not yet run with a model.**

## Idea

A self-feeding loop is not "train on everything the model says". It is:

1. sample prompts from a fixed seed set;
2. generate one candidate reply per prompt;
3. run deterministic filters (empty, short, refusal, forbidden terms,
   duplicate);
4. write the survivors as a content-free JSONL;
5. mix them with replay data and gate the next checkpoint.

The evaluator is the important part: it decides what is allowed to re-enter
training.

## Prototype

`research/self_feed.py`:

- `SelfFeedFilter(min_words, forbidden)` with `accept(prompt, reply)`;
  reasons: `empty`, `short`, `refusal`, `forbidden`, `duplicate`, `ok`.
- `harvest(prompts, generate, out_path, row_filter)` writes
  `{user, assistant, source}` rows and returns counts per reason.
- `generate` is any callable, so tests use a dict and production can pass a
  checkpoint's `generate`.

`tests/test_self_feed.py` (3 passed): short/refusal/forbidden/duplicate
rejection, accepted rows and exact stats, word normalization.

## Guardrails

- Never feed a row that trips the safety filter or a forbidden term.
- Keep the seed prompts fixed and public-safe; do not leak eval sets into the
  generator prompts.
- The harvested set is research data until a gated checkpoint proves it helps.
- Mix with replay; never train on self-generated rows alone.
- Store counts, not raw eval prompts, in public reports.

## Next

1. Wire `generate` to the 150M checkpoint and harvest 1,000 candidates from a
   fixed seed set.
2. Filter, dedupe, mix 20% with the SFT set, and run a gated SFT ablation.
3. Compare against the same SFT without self-generated rows; keep only if the
   full product gate improves.
