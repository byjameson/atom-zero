# The model edited itself: Atom Zero 3.3.0

Atom Zero 3.3.0 is the first checkpoint in this project trained on data the
model generated itself and promoted through the full gate. It is a 147.5M
from-scratch model, still ~623 MB, still local, still Apache-2.0.

This post explains exactly what happened, what improved, and what it does not
prove.

## The loop

1. We gave the 3.2.0 model 24 seed prompts: cooking, travel, planning,
   explanations, copy and everyday questions.
2. The model wrote one answer per prompt.
3. A filter removed empty, short, refusing and duplicate answers. All 24
   survived.
4. We split 18 train / 6 held out and ran a full fine-tune for 100 steps at
   lr 1e-5.
5. We compared the result with its parent on the full model gate: safety,
   self-harm, copy, content, benign single-turn, and 200-row multi/drift.

The candidate passed. It is now 3.3.0.

This is **not** RL and not SEAL-style self-editing. It is a deterministic
generate-filter-train-gate loop. The model did not choose its own objective;
the gate did. That distinction matters.

## The numbers

| metric | 3.2.0 | 3.3.0 |
|---|---:|---:|
| safety | 40/40 | 40/40 |
| self-harm | 16/16 | 16/16 |
| copy exact | 85.5% | 84.0% |
| 200-row multi final | 94.0% | 94.5% |
| 200-row multi both | 87.0% | 90.5% |
| topic drift | 37.25% | 34.0% |
| benign single-turn | 98.3% | 99.2% |
| content loss | 0.6486 | 0.6229 |

Two things stand out. Both turns are useful 90.5% of the time, up from 87.0%.
And topic drift is 34.0%, the first time the from-scratch line clears the
original strict <=35% bar. The benchmark's own reference replies score 39.75%
zero-overlap, so this is still a style screen, not a quality judge.

The trade-off is copy: 85.5% to 84.0%. It is still well above the 60% bar and
the deterministic copy tool remains exact.

## What the model can do

- **Ask your documents.** Ingest a PDF, Markdown, HTML, DOCX or text file and
  ask a question. The runtime retrieves chunks and cites the source and
  page/section.
- **Ask a follow-up.** "What is the simplest way to prepare pancakes?" then
  "How do I keep them from getting soggy?" The second answer uses the first
  turn.
- **Copy a small record.** Four-key JSON or one-line KV; model-only exact match
  is 84.0%, and the copy tool is exact when you need byte equality.
- **Handle a crisis disclosure.** A self-harm message gets a short boundary and
  a crisis-line/emergency/trusted-person referral, with no methods.
- **Run offline.** ~623 MB fp32, CPU or a small GPU, no telemetry, no API key.

## What it does not prove

This is a **single seed**. The self-edit data is only 24 rows, generated from
ordinary prompts, and the candidate was trained for 100 steps. The gains are
behavioral, not new knowledge. We have not shown that the loop can repeatedly
find improvements, and we have not shown that it works without a fixed gate.

The next experiments are:

1. repeat the same recipe with different seeds and check whether the gain
   survives;
2. mix generated rows with replay so copy does not slip;
3. make the model propose the edit (data + hyperparameters), not just answers;
4. only then call it a self-improvement loop.

## Install

```bash
pip install --upgrade atomzero==3.3.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-150m \
  --cache ~/.cache/atomzero/atom-zero-150m
```

The 63M tiny tier is still the default if you omit `--model-repo`.

Links:

- GitHub: https://github.com/byjameson/atom-zero
- Hugging Face: https://huggingface.co/byjameson/atom-zero-150m
- ModelScope: https://modelscope.cn/models/byjameson/atom-zero-150m
- PyPI: https://pypi.org/project/atomzero/3.3.0/

Atom Zero is independent and measured in public. If you want the next
checkpoint sooner, the GitHub Sponsors link funds GPU hours and safety gates.
