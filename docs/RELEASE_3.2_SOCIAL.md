# Atom Zero 3.2.0 social posts

## X

We trained a 150M model from scratch on 950M tokens.

Atom Zero 3.2.0 is out: 94.0% multi-turn final, 87.0% both turns, 85.5% exact
copy, safety 40/40, self-harm 16/16. ~623 MB, runs locally, Apache-2.0.

Weights: https://huggingface.co/byjameson/atom-zero-150m
Release: https://github.com/byjameson/atom-zero/releases/tag/v3.2.0

## LinkedIn

Atom Zero 3.2.0 is the first release from our from-scratch main line.

We trained a 147.5M-parameter decoder-only transformer on 950M tokens of our
own corpus, then post-trained it for grounded dialogue, follow-ups, exact copy
and crisis-safe replies. No Qwen base, no adapter at runtime.

Results on held-out and authored probes:
- safety 40/40, self-harm 16/16
- 200-row multi-turn: 94.0% final, 87.0% both turns
- copy exact 85.5%, key recall 96.5%
- benign single-turn 98.3%
- topic drift 37.25% (reference replies score 39.75%)

It is ~623 MB fp32, runs on CPU or a small GPU, and stays local. The 63M tiny
tier and the 1.5B bridge tier are still available.

What you can do today: ingest a PDF/Markdown/HTML/DOCX and ask cited questions,
ask a follow-up that uses the previous turn, copy a four-key JSON record, and
get a bounded crisis response with a referral.

Install: pip install atomzero==3.2.0
Then: atomzero-quickstart --model-repo byjameson/atom-zero-150m --cache ~/.cache/atomzero/atom-zero-150m

Weights: https://huggingface.co/byjameson/atom-zero-150m
Release: https://github.com/byjameson/atom-zero/releases/tag/v3.2.0

## dev.to / Medium

Use `docs/RELEASE_3.2_ARTICLE.md` as the body. Title:
"We trained a 150M model from scratch on 950M tokens — here is what it can do"

Tags: ai, machinelearning, opensource, llm

## Profile updates

- GitHub bio/description: "Local, source-cited AI. From-scratch 150M tier, 63M tiny tier, 1.5B bridge. Apache-2.0."
- ModelScope org/profile: same.
- X bio: "Building Atom Zero: local, source-cited AI. From-scratch 150M, 63M tiny, 1.5B bridge. Apache-2.0."
- LinkedIn headline: "Building Atom Zero — local, source-cited AI (150M from scratch)"
- Live demo title: "Atom Zero 3.2 — document QA demo (150M)"
