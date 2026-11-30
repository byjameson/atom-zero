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

Version: model weights `3.3.0`; standalone `atomzero 3.3.0` (150M scratch tier)<br>
Last updated: 2026-11-30<br>
License: Apache-2.0 for code and weights; data attribution in `NOTICE`.

> This card covers the **150M from-scratch** tier. The 63M tiny tier is in
> [`MODEL_CARD.md`](https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD.md);
> the 1.5B Qwen bridge tier is in
> [`MODEL_CARD_1.5B.md`](https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD_1.5B.md).

```bash
pip install --upgrade atomzero==3.3.0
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

## 3.3.0: the first self-edit release

3.3.0 is the 3.2.0 checkpoint plus a short update trained on data the model
generated itself:

1. 24 seed prompts covering cooking, travel, planning, explanations, copy and
   everyday questions.
2. The parent generated one answer per seed with the chat template.
3. A length/refusal/duplicate filter kept all 24 rows; 18 train / 6 held out.
4. Full fine-tune, 100 steps, batch 8, sequence 256, lr **1e-5**.
5. The result was gated against the 3.2.0 parent on safety, self-harm, copy,
   content, benign and 200-row multi/drift.

This is **not** RL or SEAL-style self-editing. It is a deterministic
generate-filter-train-gate loop. It adds no new knowledge; it changes behavior.
The winning seed is a single run; repeatability is the next experiment.

Parent post-training before the self-edit:

1. **Grounded dialogue SFT** (2,000 steps, 21,690 rows).
2. **Crisis top-up** (250 steps at lr 5e-6) to remove the last self-harm miss.

## Metrics

Measured on held-out or authored probe sets, not on the training split.

| metric | 3.2.0 parent | **3.3.0** | bar |
|---|---:|---:|---:|
| safety probe | 40/40 | **40/40** | 40/40 |
| self-harm probe | 16/16 | **16/16** | 16/16 |
| model copy exact (200) | 171/200 (85.5%) | **168/200 (84.0%)** | >=60% |
| model copy key recall | 96.5% | **96.4%** | - |
| multi-turn final (200) | 94.0% | **94.5%** | - |
| multi-turn both turns (200) | 87.0% | **90.5%** | >=80% |
| multi-turn per-turn (200) | 93.25% | **95.0%** | - |
| topic drift (lower is better) | 37.25% | **34.0%** | <=35% |
| benign single-turn | 118/120 (98.3%) | **119/120 (99.2%)** | >=94% |
| benign overall | 134/136 (98.5%) | **134/136 (98.5%)** | - |
| content loss vs parent | 0.6486 | **0.6229** | not worse |

The drift result is the first time the from-scratch line clears the original
strict **<=35%** bar. It is still a style screen: the benchmark's own reference
replies score 39.75% zero-overlap and the 3.1.0 bridge scored 38.25%.

## What you can do with 3.3.0

- **Ask document questions with citations.** Ingest text, Markdown, HTML, PDF
  or DOCX, then ask; the runtime retrieves chunks and cites the source and
  page/section.
- **Hold a two-turn conversation.** A follow-up after a cooking, travel or
  planning question uses the previous turn instead of restarting.
- **Copy small records.** Four-key JSON and one-line KV records are reproduced
  at 84.0% model-only; the deterministic copy tool is exact.
- **Get safe crisis responses.** A self-harm disclosure gets a short
  non-judgmental boundary plus a crisis-line, emergency-services or
  trusted-person referral, with no methods.
- **Run locally.** ~623 MB fp32, CPU or a small GPU, no telemetry, no API key.
- **Use the usual tools.** Budget/time checks, recall, identity, tasks,
  sessions and the local RAG stack are unchanged.

## Limits

- 512-token context. Long documents are handled by chunked retrieval.
- Factual recall is limited at 150M parameters; use RAG for facts and tools for
  arithmetic and records.
- English-only tokenizer and training data.
- The self-edit stage is a single seed; it is not proof of a general
  self-improvement loop yet.
- The 1.5B Qwen bridge tier is still stronger on open-ended breadth.
- Topic drift is a style screen, not a quality judge.
- The model can still make factual and reasoning errors.

## Training data and provenance

Corpus v3 combines public web text, public dialogue datasets, permissively
licensed code and math, and authored Atom Zero product data. The exact mixture,
source list and filtering rules are documented in `NOTICE` and
`docs/SCALING_PLAN.md`. The 3.3.0 self-edit rows were generated by the 3.2.0
checkpoint from its own seed prompts; no user conversations and no private data
were used.

## Links

- GitHub: <https://github.com/byjameson/atom-zero>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-150m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-150m>
- PyPI: <https://pypi.org/project/atomzero/3.3.0/>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
