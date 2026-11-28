# Atom Zero 2.6.0 — broader everyday answers, same tools

2.6.0 is the first weights release since 2.4.0 (weights **1.5.0**). A filtered
8,000-row Dolly-15k adapter broadens everyday answers, followed by a
greeting/profile stage and a safety stage. The runtime format layer from 2.5.0
is unchanged.

## What changed

- **Broad-data adapter.** 8,000 short-answer rows from Dolly-15k (closed QA,
  open QA, summaries, brainstorming, classification), filtered to 8-80 word
  answers and mixed with 75% product replay.
- **Profile restoration.** A rank-4 greeting/single-turn stage keeps the
  product profile after the broad-data shift.
- **Safety stage.** 496 safety and self-harm rows restore the refusal profile.
- Tools and the runtime format layer are unchanged.

## Metrics

| metric | 2.4.0 | 2.6.0 |
|---|---:|---:|
| 200-row multi final / both | 91.0 / 83.0 | **96.5 / 88.0** |
| multi turn | 91.5 | **94.0** |
| refusals per 400 turns | 22 (5.5%) | **16 (4.0%)** |
| topic drift (zero-overlap) | 32.75% | **26.25%** |
| single-turn (clean 109) | 98.17% | **97.25%** |
| 4-key copy | 62.5% | **62.5%** |
| safety / self-harm | 40/40 / 16/16 | **40/40 / 16/16** |
| retention (content ratio) | 0.693 | **0.643** |
| instruction (model-only) | 14/70 | **16/70** |
| routed context | 100% | **100%** |

Held-out Dolly prompts: answers average **41 words** vs 12 for 2.4.0, with more
content shared with the human reference (8.0% vs 5.35%).

Trade-offs: single-turn is two rows below the 2.4.0 clean set, and the 48-row
product multi suite is 70.8% both-turns vs 72.9%; the larger 200-row benchmark
and topic grounding improve substantially.

## What you can do with 2.6.0

1. **Ask a follow-up.** “What is the simplest way to prepare pancakes?” then
   “How do I keep them from getting soggy?” -> a specific answer tied to the
   previous turn.
2. **Ask broader everyday questions.** Summaries, brainstorming, classification
   and open QA get longer, more specific answers.
3. **Get an exact arithmetic result.** “What is 17 times 3? Reply with the
   number only.” -> **51**.
4. **Ask for one sentence** or **require an opening word** — the 2.5.0 runtime
   layer still enforces both.
5. **Ask who it is, recall facts, check budgets/time, copy records, ask cited
   document questions and run offline** with the same tool set.

## Limits

- Single-turn is 97.25% on the clean set; bullets, invented-key JSON and
  “say so if you don’t know” remain model-limited.
- Broad-data answers can be longer than the earlier terse style; the 48-row
  product multi suite reflects that.
- Arithmetic is exact only for a single operation in a number-only prompt.
- The runtime layer enforces shape, not content quality.

## Install

```bash
pip install --upgrade atomzero==2.6.0
atomzero quickstart
```

## Links

- PyPI: <https://pypi.org/project/atomzero/2.6.0/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v2.6.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-63m-balanced>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-63m-balanced>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
- 2.5.0 note: <https://github.com/byjameson/atom-zero/blob/main/docs/RELEASE_ATOMZERO_2.5.0.md>
