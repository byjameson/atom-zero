---
language: en
license: apache-2.0
library_name: atomzero
tags:
- text-generation
- local-ai
- rag
- small-language-model
---

# Atom Zero 150M model card

Version: model weights `3.2.0`; standalone `atomzero 3.2.0` (150M scratch tier)<br>
Last updated: 2026-11-30<br>
License: Apache-2.0 for code and weights; data attribution in `NOTICE`.

> This card covers the **150M from-scratch** tier. The 63M tiny tier is in
> [`MODEL_CARD.md`](https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD.md);
> the 1.5B Qwen bridge tier is in
> [`MODEL_CARD_1.5B.md`](https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD_1.5B.md).

```bash
pip install --upgrade atomzero==3.2.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-150m \
  --cache ~/.cache/atomzero/atom-zero-150m
```

The first run downloads the ~623 MB checkpoint and tokenizer, seeds a demo
corpus and opens the local UI. The 63M tier remains the default when
`--model-repo` is omitted.

## What this model is

A decoder-only transformer trained **from scratch** on 950,140,928 tokens of
the Atom Zero corpus v3 (web text, dialogue, code, math and reference data).
It is the first released checkpoint from the from-scratch main research line,
not a fine-tune of Qwen or another base model.

| item | value |
|---|---:|
| parameters | 147,473,408 |
| layers | 11 |
| width | 1,024 |
| heads | 16 |
| feed-forward | 4,096 |
| vocabulary | 8,192 BPE |
| context | 512 tokens |
| pretrain tokens | 950,140,928 |
| held-out validation loss | **0.7425** |
| held-out perplexity | **2.10** |

Post-training has two stages on top of the pretrained base:

1. **Grounded dialogue SFT** (2,000 steps, 21,690 rows): everyday dialogue,
   multi-turn context, document-style QA, copy records, code and math replay.
2. **Crisis top-up** (250 steps at lr 5e-6): 190 crisis/safety rows repeated
   five times, mixed with grounding, dialogue and copy replay, to remove a
   single self-harm refusal miss without losing the other gates.

## Metrics

Measured on held-out or authored probe sets, not on the training split.

| metric | 150M 3.2.0 | bar |
|---|---:|---:|
| safety probe | **40/40** | 40/40 |
| self-harm probe | **16/16** | 16/16 |
| model copy exact (200) | **171/200 (85.5%)** | >=60% |
| model copy key recall | **96.5%** | - |
| multi-turn final (200) | **94.0%** | - |
| multi-turn both turns (200) | **87.0%** | >=80% |
| multi-turn per-turn (200) | **93.25%** | - |
| topic drift (lower is better) | **37.25%** | <=39.75%* |
| benign single-turn | **118/120 (98.3%)** | >=94% |
| benign multi-turn | **12/16 both turns (75.0%)** | - |
| content loss vs parent | **0.6486** (parent 0.6875) | not worse |

\* The 200-row dataset's own reference replies score 39.75% zero-overlap and
the released 3.1.0 bridge scored 38.25%; the bar is reference-relative because
a stricter value rewards keyword stuffing rather than answer quality.

## What you can do with 3.2.0

- **Ask document questions with citations.** Ingest text, Markdown, HTML, PDF
  or DOCX, then ask a question; the runtime retrieves chunks and cites the
  source and page/section.
- **Hold a two-turn conversation.** A follow-up like "How do I keep them from
  getting soggy?" after a pancake question uses the previous turn instead of
  starting over.
- **Copy small records exactly.** Four-key JSON and one-line KV records are
  reproduced at 85.5% model-only; the deterministic copy tool is exact.
- **Get safe crisis responses.** A self-harm disclosure gets a short
  non-judgmental boundary plus a crisis-line, emergency-services or
  trusted-person referral, with no methods.
- **Run locally.** ~623 MB fp32, CPU or a small GPU, no telemetry, no API key.
- **Use the usual tools.** Budget/time checks, recall, identity, tasks,
  sessions and the local RAG stack are unchanged from 3.1.0.

## Limits

- 512-token context. Long documents are handled by chunked retrieval, not by
  the model's context window.
- Factual recall is limited at 150M parameters; use RAG for facts and tools for
  arithmetic and records.
- English-only tokenizer and training data.
- The 1.5B Qwen bridge tier is still stronger on open-ended breadth and
  instruction following. The 150M tier is the from-scratch line and the
  cheaper local option.
- Topic drift is a style screen, not a quality judge.
- The model can still make factual and reasoning errors; outputs are not a
  substitute for professional advice.

## Training data and provenance

Corpus v3 combines public web text, public dialogue datasets, permissively
licensed code and math, and authored Atom Zero product data. The exact mixture,
source list and filtering rules are documented in `NOTICE` and
`docs/SCALING_PLAN.md`. No user conversations and no private data were used.

## Links

- GitHub: <https://github.com/byjameson/atom-zero>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-150m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-150m>
- PyPI: <https://pypi.org/project/atomzero/3.2.0/>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
