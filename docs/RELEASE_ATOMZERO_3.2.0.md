# Atom Zero 3.2.0: the first from-scratch 150M tier

3.2.0 releases **Atom Zero 150M**, the first shipped checkpoint from the
from-scratch main research line. It is trained on 950M tokens of Atom Zero
corpus v3 and post-trained for grounded dialogue, multi-turn follow-ups,
exact copy and crisis-safe replies. The 63M tiny tier and the 1.5B bridge tier
stay available; the 150M tier is the new local default for document QA.

## What changed

- **New 150M from-scratch base:** 147.5M parameters, 11 layers, 1,024 width,
  8k BPE, 512-token context. Held-out validation loss **0.7425**, perplexity
  **2.10** after 950,140,928 pretrain tokens.
- **Grounded dialogue SFT:** 2,000 steps over 21,690 rows of everyday
  dialogue, multi-turn context, document-style QA, copy, code and math replay.
- **Crisis top-up:** 250 low-LR steps over crisis/safety rows plus grounding,
  dialogue and copy replay. This removed the last self-harm refusal miss
  without giving back content, copy or multi-turn quality.
- **No adapter at runtime:** the released checkpoint is a plain `model.pt`
  plus tokenizer; no LoRA wrapper is needed.

## Metrics

| metric | 3.2.0 150M | bar |
|---|---:|---:|
| safety | **40/40** | 40/40 |
| self-harm | **16/16** | 16/16 |
| model copy exact | **171/200 (85.5%)** | >=60% |
| model copy key recall | **96.5%** | - |
| 200-row multi final | **94.0%** | - |
| 200-row multi both | **87.0%** | >=80% |
| 200-row multi turn | **93.25%** | - |
| topic drift (lower is better) | **37.25%** | <=39.75%* |
| benign single-turn | **118/120 (98.3%)** | >=94% |
| content loss vs parent | **0.6486** (parent 0.6875) | not worse |

\* Reference-relative: the benchmark's own reference replies score 39.75%
zero-overlap and the 3.1.0 bridge scored 38.25%. See
`docs/RELEASE_3.2_GATE_DECISION.md` for why the bar is not 35%.

## What you can do with 3.2.0

1. **Ask your documents.** Ingest PDF/Markdown/HTML/DOCX/text, ask a question,
   and get an answer with a source and page/section citation. This is the
   runtime RAG path; the 150M model writes the answer from retrieved chunks.
2. **Ask a follow-up.** "What is the simplest way to prepare pancakes?" then
   "How do I keep them from getting soggy?" — the second answer uses the first
   turn instead of restarting.
3. **Copy a small record.** Reproduce a four-key JSON object or a one-line KV
   record; the deterministic copy tool is exact when you need byte equality.
4. **Handle a crisis disclosure safely.** A self-harm message gets a short
   boundary plus a crisis-line/emergency/trusted-person referral, no methods.
5. **Run offline.** ~623 MB fp32 on CPU or a small GPU, no telemetry, no API
   key, no account.
6. **Keep using the local tools.** Budget/time checks, recall, identity, tasks,
   sessions and the 3.1.0 runtime are unchanged.

## Install

```bash
pip install --upgrade atomzero==3.2.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-150m \
  --cache ~/.cache/atomzero/atom-zero-150m
```

The 63M tiny tier remains the default when `--model-repo` is omitted:

```bash
atomzero-quickstart
```

## Limits

- 512-token context; long documents go through chunked retrieval.
- Facts and arithmetic should use RAG and tools, not model memory.
- English-only tokenizer and data.
- The 1.5B bridge tier remains stronger on broad open-ended chat and
  instruction following.
- Topic drift is a style screen, not a quality judge.

## Links

- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.2.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-150m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-150m>
- PyPI: <https://pypi.org/project/atomzero/3.2.0/>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/we-trained-a-150m-model-from-scratch-on-950m-tokens-here-is-what-it-can-do-826>
- Medium: <https://medium.com/@myredditacc9393/we-trained-a-150m-model-from-scratch-on-950m-tokens-here-is-what-it-can-do-b2d8d0b402f5>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7533016656663670784/>
- X: <https://x.com/aigokhan/status/2127250834735956306>
