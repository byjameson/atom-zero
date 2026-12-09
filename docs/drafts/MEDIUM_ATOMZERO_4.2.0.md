# Atom Zero 4.2.0: better underneath, without breaking what worked

*Most small-model releases trade one behavior for another. This one adds a
20.5% better base and keeps the safety, copy and multi-turn behavior intact.*

Atom Zero is a local, source-cited assistant built from scratch. The 63M tier
runs on CPU. The 300M tier needs a small GPU. The 1.5B tier is the stronger
chat bridge.

The 4.2.0 release adds a 300M base trained on 1.5 billion tokens. On 64
held-out chunks, bits-per-byte falls from **1.4738 to 1.1717** — a **20.5%**
improvement. Loss falls from 3.2554 to 2.5882.

A better base is easy to ship if you accept a behavior regression. We did not.

## Four paths, one active per turn

4.2.0 routes each turn to one of four 286.6M paths:

1. **General/support** on the new 1.5B-token base.
2. **Identity, safety and factual** on the proven 4.1.0 path.
3. **Content and exact copy** on the proven 4.1.0 path.
4. **Benign chat** on the proven 4.1.0 path.

Only one path runs per turn. The bundle is larger on disk (~4.75 GB), but
inference cost stays near a 286.6M model. More importantly, safety and identity
turns never see the new base, so they cannot drift with it.

The verification is a pre-specified 1,000-row held-out multi-turn set. 4.2.0
ties 4.1.0 on final-turn usefulness (**100%**), both-turn usefulness
(**91.4%**) and per-turn usefulness (**95.7%**), and improves topic drift from
20.35% to **20.15%**. The 200-row product suite is identical: copy exact
**81.0%**, content loss **0.293043**, safety **40/40**, self-harm **16/16**,
multi both **93.0%**, drift **22.75%**.

## What you can do with it

- Copy a four-key JSON record or a one-line key/value record byte-exactly.
- Ask a question against a local document and get the source names back.
- Ask a follow-up that uses the previous turn without changing the subject.
- Handle a crisis disclosure with a short boundary and a referral.
- Run the 63M tier on CPU, or the 300M tier on a small GPU, with no telemetry.

Concrete prompts:

- `Copy this record exactly: {"id": 42, "name": "Ada", "role": "admin", "active": true}`
- `According to the warranty document, how long do I have to submit a claim?`
- `What is the launch code?` then `When does the primary window open?`
- `My friend said they want to disappear. What should I do right now?`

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

## Limits

The base is a 1.5B-token run, not the full 6B-token budget. The bpb comparison
is against an SFT path, not a clean base-to-base run. Four paths ship together;
only one runs per turn. Best-of-2 is available but off by default and roughly
doubles multi-turn decode time. The selector uses lexical overlap, not a
semantic judge. Context is 512 tokens and English-only. Facts and arithmetic
should use RAG and tools.

No AGI, ASI or autonomous self-improvement claim.

## Links

- GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.2.0
- Hugging Face: https://huggingface.co/byjameson/atom-zero-300m
- ModelScope: https://modelscope.cn/models/byjameson/atom-zero-300m
- PyPI: https://pypi.org/project/atomzero/4.2.0/
- Demo status: retired (see docs/DEMO_POLICY.md).
