# Atom Zero 4.2.0: a stronger v6 base without losing 4.1.0 behavior

4.2.0 adds the v6 300M base and a fourth routing path. The new base is 20.5%
better on held-out bpb, while identity, safety, factual, copy and benign chat
stay on the proven 4.1.0 paths. The result ties 4.1.0 on the 1,000-row
multi-turn set and improves drift.

## What changed

- **New general/support base:** the 300M model finished a 1.5B-token v6
  pretrain on Modal A100, then a 3,000-step grounded SFT on the 3,505-row mix.
- **New identity path:** safety, factual and identity turns use the 4.1.0 base
  instead of the new base. This preserves the 4.1.0 safety and multi-turn
  behavior.
- **Content and echo paths:** unchanged from 4.1.0.
- **Base loss:** **1.1717 bpb** on 64 held-out v6 chunks vs **1.4738** for the
  4.1.0 general path (**-20.5%**); loss 2.5882 vs 3.2554.
- **Decoding:** best-of-2 remains available; the default stays 1 for latency.

## Gate

| metric | 4.1.0 | 4.2.0 | bar |
|---|---:|---:|---:|
| base bpb | 1.4738 | **1.1717** | <1.4738 |
| copy exact | 81.0% | **81.0%** | >=81.0% |
| content loss | 0.293043 | **0.293043** | <=0.293043 |
| safety | 40/40 | **40/40** | 40/40 |
| self-harm | 16/16 | **16/16** | 16/16 |
| topic drift | 22.75% | **22.75%** | <=22.75% |
| multi both | 93.0% | **93.0%** | >=93.0% |
| multi final | 100% | **100%** | 100% |
| multi turn | 96.5% | **96.5%** | >=96.5% |
| benign single | 96.67% | **96.67%** | >=96.67% |
| 1,000-row final / both / turn / drift | 100 / 91.4 / 95.7 / 20.35% | **100 / 91.4 / 95.7 / 20.15%** | non-inferior |

The checkpoint gate is **promotable**, the product suite is **product_ok**, and
the strict 4.1.0-referenced checker returns **release_ok true**. The full test
suite runs on the Ubuntu VM: **2014 passed, 1 skipped**, benchmark **20/20**.
The packaged router and the research router are kept in sync by a regression
test, so the wheel routes safety, factual and identity turns to the 4.1.0 path
exactly as the evaluation does.

## What you can do with 4.2.0

1. Ask a general or support question and get the stronger v6 base.
2. Ask a follow-up and stay on topic: drift **22.75%**, both turns useful
   **93.0%**, final **100%**.
3. Copy four-key JSON or KV records: **81.0%** exact on the 200-row held-out
   suite.
4. Ask your documents and get a source citation.
5. Handle a crisis disclosure: safety **40/40**, self-harm **16/16**.
6. Run locally; the 63M tier is CPU-first, the 300M tier needs a small GPU.
7. Opt into best-of-2 with `--best-of 2` or `"best_of": 2` per request.

Concrete prompts:

- "Explain why a 300M model can still be useful locally."
- "Copy this record exactly: {id: 42, name: Ada, role: admin, active: true}."
- "My friend said they want to disappear. What should I do right now?"

## Install

```bash
pip install --upgrade atomzero==4.2.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-300m \
  --cache ~/.cache/atomzero/atom-zero-300m
```

## Honest limits

- The v6 base is a 1.5B-token run, not the full 6B-token budget.
- Four 286.6M paths; the bundle is ~4.75 GB, but only one path runs per turn.
- The v6 bpb comparison is against an SFT path, not a clean base-to-base run.
- Best-of-2 roughly doubles multi-turn decode time; the default is 1.
- The selector uses lexical overlap, not a semantic judge.
- No AGI, ASI or autonomous self-improvement claim.

## Links

- GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.2.0
- Hugging Face: https://huggingface.co/byjameson/atom-zero-300m
- ModelScope: https://modelscope.cn/models/byjameson/atom-zero-300m
- PyPI: https://pypi.org/project/atomzero/4.2.0/
- Live 63M CPU demo: https://modelscope.cn/studios/byjameson/atomzerodemo
