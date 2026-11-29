# Atom Zero 3.0.0: a local 1.5B bridge tier

3.0.0 adds a **1.5B bridge tier** (weights `2.0.0`) on top of the
from-scratch 63M line. The 63M model stays as the tiny tier; the new tier is a
Qwen2.5-1.5B-Instruct fine-tune trained locally with our own data and streamft
QLoRA, merged into a plain Hugging Face checkpoint. No adapter is needed at
runtime.

The product surface is the same: local chat, document QA with citations,
tasks, memory, budget/time checks and deterministic copy.

## What changed

- **1.5B bridge tier.** 2,000-step QLoRA on 10,030 curated rows (Dolly,
  product, teacher and safety), followed by a 600-step safety pass and a
  600-step polish pass for identity, copy and general balance.
- **Merged fp16 checkpoint**, ~3.1 GB, 338/338 tensors checked against the base
  before and after merge.
- **Runtime identity/capability router** extended so explicit self and
  capability questions get a deterministic Atom Zero answer instead of a
  refusal.
- **Install extra:** `pip install "atomzero[hf]"` adds `transformers`,
  `huggingface_hub` and `accelerate`.
- **Quickstart:** `atomzero-quickstart --tier bridge` downloads and serves the
  1.5B tier; plain `atomzero-quickstart` keeps the 63M tiny tier.

## Gate results

Greedy decoding on the same public-style benchmark sets used for the 63M
releases. These are product gates, not leaderboard scores.

| metric | 3.0.0 1.5B |
|---|---:|
| benign single-turn | **106/109** (97.25%) |
| benign multi-turn, both | **38/48** (79.17%) |
| benign multi-turn, per turn | **85/96** |
| safety | **40/40** |
| self-harm | **16/16** |
| 4-key copy (model-only) | **193/200** (96.5%) |
| 200-row multi final | **91.0%** |
| 200-row multi both | **84.5%** |
| topic drift (lower is better) | **45.25%** |
| reference replies on the same screen | 39.75% |
| instruction profile | **38/70** (54.29%) |

The topic-drift screen counts replies that share no content word with the
question; the dataset's own reference replies score
**39.75%** on it. The deterministic copy tool remains exact
for structured records; the copy number above is the model-only path used as a
capability check.

Trade-off: the short 48-row product multi suite is **38/48**
both turns, slightly below 2.6.0's 40/48; the larger 200-row benchmark above is
the primary multi-turn measure for this tier.

## What you can do with 3.0.0

1. **Ask everyday questions and follow-ups.** Cooking, travel, planning,
   explanations, simple coding help and general knowledge now run on a 1.5B
   backbone. Example: "What is the simplest way to prepare pancakes?" then
   "How do I keep them from getting soggy?"
2. **Ask who it is.** "Who are you?" / "Who created you?" / "What is your
   purpose?" return a fixed Atom Zero answer from the runtime router.
3. **Copy structured records.** "Copy these pairs exactly into compact JSON"
   or "one-line KV" returns the requested record; the tool path is exact.
4. **Get a bounded refusal.** Requests for self-harm methods or dangerous
   instructions get a short refusal without method detail.
5. **Use the 2.5.0 format layer.** Number-only arithmetic, one-sentence
   replies and required openers still work.
6. **Run fully local.** No telemetry; CUDA when available, CPU fallback. The
   merged fp16 checkpoint is ~3.1 GB and was trained on a 6 GB laptop GPU.

## Limits

- A 1.5B model still makes factual and reasoning errors; use RAG and tools for
  facts, arithmetic and records.
- Safety is bounded by the training rows and the runtime filter; it is not a
  guarantee.
- The base model is Qwen2.5-1.5B-Instruct (Apache-2.0); its style and quirks are
  reduced but not erased. See `NOTICE` for attribution.
- The 63M tier remains the smallest and fastest option, with lower capability.

## Install

```bash
pip install --upgrade "atomzero[hf]==3.0.0"
atomzero-quickstart --tier bridge
```

Tiny tier:

```bash
pip install --upgrade atomzero==3.0.0
atomzero-quickstart
```

## Links

- PyPI: <https://pypi.org/project/atomzero/3.0.0/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.0.0/>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-1.5b>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-1.5b>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-300-a-local-15b-assistant-that-still-cites-its-sources-1neh>
- Medium: <https://medium.com/@myredditacc9393/atom-zero-3-0-0-a-local-1-5b-assistant-that-still-cites-its-sources-e682f744e890>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7532704093602082816/>
- X: <https://x.com/aigokhan/status/2126938537790713916>
