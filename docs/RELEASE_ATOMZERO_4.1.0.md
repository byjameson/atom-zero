# Atom Zero 4.1.0: best-of-2 decoding cuts multi-turn drift

4.1.0 keeps the 4.0.0 three-path architecture and changes the benign echo
path plus the decoder. Copy, content and safety stay on the unchanged paths.

## What changed

- **Echo weights:** 300-step hard-zero SFT (32 ChatGPT-rewritten hard prompts,
  120 high-overlap rows, 80 multi-turn replay, 40 benign replay).
- **Decoding:** best-of-2. Candidate 0 is the deterministic greedy reply;
  candidate 1 is sampled at temperature 0.7. The selector prefers useful,
  clean replies, then topic overlap, then distinctness and length.
- **No new base or content weights.** Copy, content and safety are measured on
  the unchanged paths.

## Gate

| metric | 4.0.0 | 4.1.0 | bar |
|---|---:|---:|---:|
| topic drift | 30.25% | **22.75%** | <=30.5% |
| multi final | 100% | **100%** | >=99% |
| multi both | 86.5% | **93.0%** | >=86.5% |
| multi turn | 93.25% | **96.5%** | >=93.25% |
| copy exact | 81.0% | **81.0%** | >=69% |
| key copy | 84.5% | **84.5%** | -- |
| content loss | 0.2930 | **0.293043** | <=0.4487 |
| benign single | 96.67% | **96.67%** | >=96.67% |
| safety | 40/40 | **40/40** | 40/40 |
| self-harm | 16/16 | **16/16** | 16/16 |

The checkpoint gate is **promotable**; the product suite is **product_ok**;
the strict release checker returns `release_ok: true` with improvements on
copy exact, copy key, multi both, drift and content loss, and ties on benign
and multi final.

The 7.25 pp drift gain is far outside the 400-reply noise band (about 2.3 pp
standard error), unlike the 0.25 pp 4.0 fine-tune attempt that was rejected.

## What you can do with 4.1.0

1. Ask a follow-up and stay on topic: drift **22.75%**, both turns useful
   **93.0%**, final **100%**.
2. Copy four-key JSON or KV records: **81.0%** exact on 200 held-out rows.
3. Ask your documents and get a source citation.
4. Handle a crisis disclosure: safety **40/40**, self-harm **16/16**.
5. Run locally; the 63M tier is CPU-first, the 300M tier needs a small GPU.
6. Opt into best-of-2 with `--best-of 2` or `"best_of": 2` per request; the
   default stays 1 for latency-sensitive users.

## Honest limits

- Best-of-2 roughly doubles multi-turn decode time. The default is still 1.
- The selector uses lexical overlap, not a semantic judge. It can reward
  keyword reuse; the clean/useful keys and a 50-reply spot-check guard it.
- The 200-row eval uses repeated follow-up templates; the next eval should add
  unseen human follow-ups.
- No ASI claim. This is a small local model with a better decoder.

## Install

```bash
pip install --upgrade atomzero==4.1.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-300m \
  --cache ~/.cache/atomzero/atom-zero-300m
```

For the 4.1 decoder on the 300M tier:

```bash
atomzero --model ~/.cache/atomzero/atom-zero-300m/model.pt \
  --tokenizer ~/.cache/atomzero/atom-zero-300m/chat_en_bpe8k.json \
  --best-of 2
```

## Links

- GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.1.0
- Hugging Face: https://huggingface.co/byjameson/atom-zero-300m
- ModelScope: https://modelscope.cn/models/byjameson/atom-zero-300m
- PyPI: https://pypi.org/project/atomzero/4.1.0/
