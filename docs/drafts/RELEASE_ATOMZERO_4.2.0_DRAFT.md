# Atom Zero 4.2.0: a stronger v6 base

Draft — fill every TBD from the 4.2.0 gate before publishing. No claim in this
file is final until `research/release_4_2_check.py` returns `release_ok: true`.

## What changed

- **New general base:** the 300M model finished a 1.5B-token v6 pretrain on
  Modal A100, then a 1,000-step grounded SFT on the 3,505-row mix
  (`--freeze first-half`, batch 1 / seq 256). SFT eval loss fell
  **2.9346 → 2.5563**; content loss **3.2443 → 2.9446**.
- **Content and echo paths:** unchanged from 4.1.0, so copy, safety and
  multi-turn behavior stay on the proven paths.
- **Decoding:** best-of-2 remains available; the default stays 1 for latency.
- **New base loss:** **1.1717 bpb** on the 64 held-out v6 chunks vs **1.4738**
  for the 4.1.0 general path (**-20.5%**).

## Gate

| metric | 4.1.0 | 4.2.0 | bar |
|---|---:|---:|---:|
| base bpb | 1.4738 | 1.1717 | <1.4738 |
| copy exact | 81.0% | TBD | >=81.0% |
| content loss | 0.293043 | TBD | <=0.293043 |
| safety | 40/40 | TBD | 40/40 |
| self-harm | 16/16 | TBD | 16/16 |
| topic drift | 22.75% | TBD | <=22.75% |
| multi both | 93.0% | TBD | >=93.0% |
| multi final | 100% | TBD | 100% |
| multi turn | 96.5% | TBD | >=96.5% |
| VM tests | 2006 | TBD | >=2006 |
| benchmark | 20/20 | TBD | 20/20 |

Decision: TBD (`research/release_4_2_check.py`).

## What you can do with 4.2.0

1. Ask a general question and get a reply from the stronger v6 base.
2. Ask a follow-up and stay on topic (content/echo paths are the 4.1.0 ones).
3. Copy four-key JSON or KV records with the 4.1.0 copy path.
4. Ask your documents and get a source citation.
5. Handle a crisis disclosure with the 4.1.0 safety paths.
6. Run locally: the 63M tier is CPU-first; the 300M tier needs a small GPU.
7. Opt into best-of-2 with `--best-of 2` or `"best_of": 2` per request.

Concrete prompts to include in the post:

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
- The v6 bpb comparison is against an SFT path, not a clean base-to-base run.
- Best-of-2 roughly doubles multi-turn decode time; the default is 1.
- The selector uses lexical overlap, not a semantic judge.
- No AGI, ASI or autonomous self-improvement claim.

## Links

- GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.2.0
- Hugging Face: https://huggingface.co/byjameson/atom-zero-300m
- ModelScope: https://modelscope.cn/models/byjameson/atom-zero-300m
- PyPI: https://pypi.org/project/atomzero/4.2.0/
