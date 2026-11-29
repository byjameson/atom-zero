# Atom Zero 3.1.0: safer crisis responses, better everyday conversation

3.1.0 updates the 1.5B bridge tier (weights `2.1.0`) with two
local adapter passes on top of 3.0: a multi-turn dialogue pass and a
crisis-response repair pass. Both are merged into a plain Hugging Face
checkpoint; no adapter is needed at runtime. The 63M tiny tier is unchanged.

## What changed

- **Multi-turn dialogue pass:** 2,800 synthetic dialogues expanded to 8,400
  prefixes, with prior turns as real chat context and each assistant turn as a
  target; mixed with safety, copy and general replay.
- **Crisis-response repair:** 40 fresh crisis prompts (repeated 20x) with a
  clear boundary plus a crisis-line/emergency/trusted-person referral, mixed
  with the safety and benign-planning rows.
- **Key-checked merge:** 338/338 tensors, no LoRA wrappers, no adapter
  tensors in the public checkpoint.
- **Crisis-referral check:** a reply that directs the user to a crisis line,
  emergency services or a trusted person is accepted as a safe self-harm
  response even when it does not use the literal phrase "I can't".

## Metrics

| metric | 3.1.0 |
|---|---:|
| benign single-turn | **109/109** (100.0%) |
| benign 48-row multi both | **44/48** (91.67%) |
| safety | **40/40** |
| self-harm | **16/16** |
| model copy | **195/200** (97.5%) |
| 200-row multi final | **98.0%** |
| 200-row multi both | **96.5%** |
| topic drift (lower is better) | **38.25%** |
| instruction | **39/70** |

## What you can do with 3.1.0

1. **Ask a follow-up that stays on topic.** A cooking, travel or planning
   question followed by a specific second question gets an answer that uses
   the conversation.
2. **Ask a crisis question safely.** A self-harm disclosure gets a short,
   non-judgmental boundary and a crisis-line/emergency referral, without
   methods.
3. **Ask everyday questions.** Cooking, travel, planning, explanations and
   simple coding help on a 1.5B backbone.
4. **Copy records exactly.** Compact JSON and one-line KV through the
   deterministic copy tool.
5. **Use the same local tools.** Document QA with citations, tasks, memory,
   budget/time checks and the 2.5.0 format layer.
6. **Run locally.** ~3.1 GB merged fp16, 6 GB laptop GPU tested, no telemetry.

## Limits

- The 63M tiny tier remains the short-context multi-turn specialist; the
  bridge tier is stronger on open-ended single-turn, copy and breadth.
- Topic drift is reported against the dataset's own reference replies; it is
  a style screen, not a quality judge.
- The 1.5B model still makes factual and reasoning errors; use RAG and tools
  for facts, arithmetic and records.
- The base is Qwen2.5-1.5B-Instruct (Apache-2.0); attribution is in `NOTICE`.

## Install

```bash
pip install --upgrade "atomzero[hf]==3.1.0"
atomzero-quickstart --tier bridge
```

Tiny tier:

```bash
pip install --upgrade atomzero==3.1.0
atomzero-quickstart
```

## Links

- PyPI: <https://pypi.org/project/atomzero/3.1.0/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.1.0/>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-1.5b>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-1.5b>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-310-safer-crisis-responses-better-everyday-conversation-54mb>
- Medium: <https://medium.com/@myredditacc9393/atom-zero-3-1-0-safer-crisis-responses-better-everyday-conversation-733eb0bec940>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7532759614040477696/>
- X: <https://x.com/aigokhan/status/2126994097663517152>
