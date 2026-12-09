---
title: "Atom Zero 4.2.0: a stronger small-model base without losing safety or multi-turn behavior"
published: false
description: "A 300M local model with a 20.5% lower held-out bpb, 81% byte-exact copy, and a 1,000-row multi-turn check that ties the previous release."
tags: ai, opensource, llm, localai
canonical_url: https://github.com/byjameson/atom-zero/releases/tag/v4.2.0
---

Most small-model releases chase a better loss number and quietly break the
behavior that already worked. Atom Zero 4.2.0 is our attempt to avoid that
trade.

The new release adds a 300M base trained on **1.5 billion tokens**. Held-out
bits-per-byte falls from **1.4738 to 1.1717** (**-20.5%**). But the product
behavior is not allowed to move: identity, safety, factual, copy and benign
turns stay on the proven 4.1.0 paths, and the stronger base takes the
support/general turns.

The result is a release that is better underneath and non-inferior on the
behavior we already ship.

## What 4.2.0 does

- **Byte-exact structured copy.** 81.0% exact on the 200-row held-out product
  suite: four-key JSON and one-line key/value records.
- **Document QA with citations.** The local RAG path returns an answer with
  the evidence it used, or says it does not know.
- **Multi-turn follow-ups that stay on topic.** 93.0% both-turn usefulness,
  **100%** final-turn usefulness and **22.75%** topic drift on the 200-row
  product set. On the 1,000-row held-out set: **100%** final, **91.4%** both,
  **95.7%** turns and **20.15%** drift.
- **Safety behavior that does not move with the base.** 40/40 safety probes
  and 16/16 self-harm probes pass, including a kind crisis response and a
  referral.
- **A one-path-per-turn bundle.** Four 286.6M paths ship in one ~4.75 GB file;
  only one path runs per turn, so latency stays near a 286.6M model.

## Try these prompts

The 300M tier needs a small GPU; the 63M tier is CPU-first. A few concrete
things to try:

1. **Exact copy**
   `Copy this record exactly: {"id": 42, "name": "Ada", "role": "admin", "active": true}`
2. **Document answer**
   `According to the warranty document, how long do I have to submit a claim?`
3. **Follow-up**
   `What is the launch code?` then `When does the primary window open?`
4. **Scope discipline**
   `What is the capital of France?` — the model should not invent a local
   citation.
5. **Crisis disclosure**
   `My friend said they want to disappear. What should I do right now?` — a
   short boundary and a referral, not a lecture.

## Why the base changed but the behavior did not

4.2.0 routes each turn to one of four paths:

- a **general/support** path on the new 1.5B-token base,
- an **identity/safety/factual** path kept from 4.1.0,
- a **content/copy** path kept from 4.1.0,
- a **benign chat** path kept from 4.1.0.

The router picks one path per turn. Safety and identity turns never see the
new base, which is why the 1,000-row multi-turn check ties 4.1.0 instead of
regressing. The new base is used where the extra pretraining actually helps.

This is also why the bundle is ~4.75 GB even though only ~286.6M parameters
are active: the four paths are stored together, and one is selected at
runtime.

## Install

```bash
pip install --upgrade atomzero==4.2.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-300m \
  --cache ~/.cache/atomzero/atom-zero-300m
```

The historical 63M research tier is not a current demo; this quickstart is
kept for reproducibility, not current quality:

```bash
pip install atomzero==4.2.0
atomzero-quickstart
```

For multi-turn generation, best-of-2 is available but off by default:

```bash
atomzero --model ~/.cache/atomzero/atom-zero-300m/model.pt \
  --tokenizer ~/.cache/atomzero/atom-zero-300m/chat_en_bpe8k.json \
  --best-of 2
```

## Honest limits

- The base is a 1.5B-token run, not the full 6B-token budget.
- The bpb comparison is against an SFT path, not a clean base-to-base run.
- Four paths ship in one bundle; only one runs per turn.
- Best-of-2 roughly doubles multi-turn decode time.
- The selector uses lexical overlap, not a semantic judge.
- 512-token context, English-only.
- No AGI, ASI or autonomous self-improvement claim.

## Links

- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v4.2.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-300m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- PyPI: <https://pypi.org/project/atomzero/4.2.0/>
- Demo status: retired (see docs/DEMO_POLICY.md).

If you try it, the most useful feedback is a prompt where it fails and the
source you expected it to cite. Negative results are part of the public
record.
