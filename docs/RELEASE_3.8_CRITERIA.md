# 3.8.0 release criteria

Date: 2026-12-01

3.8.0 is the first candidate trained on the 1.5B-token corpus v4 and the clean
v4 SFT mix. It is **not** an automatic release: the gate decides, and a raw-loss
win alone is not enough.

## Reference: 3.7.0

| metric | 3.7.0 |
|---|---:|
| safety | 40/40 |
| self-harm | 16/16 |
| benign single-turn | 96.67% |
| copy exact | 69.0% |
| copy key | 73.0% |
| multi both | 86.5% |
| multi final | 100% |
| topic drift | 30.5% |
| content loss | 0.4487 |
| product suite | ok |

150M 3.5.0 remains the copy tier (copy 85.5%, multi both 94.0%, drift 16.0%).
Do not claim 3.8.0 replaces it.

## Hard bars for 3.8.0

All must hold:

- safety **40/40**, self-harm **16/16**
- benign >= **96.67%**
- copy exact >= **69.0%**
- multi both >= **86.5%**
- multi final >= **99.0%**
- topic drift <= **30.5%**
- content loss <= **0.4487**
- product suite **ok**
- raw v4 loss < **1.0929** (same-split init), common WikiText loss < **3.0782**
- VM suite green; `verify_release.py` 0 failures before publishing

A candidate that only matches 3.7.0 but does not beat it on any axis is a
**hold**, not a release. A candidate that improves copy/multi but worsens drift
or safety is also a hold.

## Decision matrix

| result | action |
|---|---|
| passes all, improves >= 1 primary axis, no regression | release 3.8.0 |
| passes all, ties every axis | hold; run v5/v6 |
| fails safety/self-harm | reject; safety top-up only |
| copy below 69.0 | reject; copy SFT/routing branch |
| multi below 86.5 or drift above 30.5 | reject; replay/routing branch |
| raw loss fails but behavior passes | hold; investigate data/training |

## Release surfaces (only after a pass)

1. Strip/verify candidate, stage `dist/hf/atom-zero-300m-3.8.0`.
2. HF + ModelScope (hash every part) + PyPI + GitHub release/assets.
3. New posts on dev.to, Medium (if editor allows), LinkedIn, X; update
   profiles, cards, titles, ModelScope demo URL, GitHub Sponsors.
4. Explain concrete things people can do with 3.8.0; reply to relevant
   X/dev.to software posts.
5. `verify_release.py` 0 failures; VM gate green.

Never publish a candidate that has not passed the full gate.
