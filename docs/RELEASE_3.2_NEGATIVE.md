# 3.2 from-scratch 63M candidate: negative result

## Decision

**Do not release 3.2.0.** The 63M from-scratch base is trained and the SFT
pipeline works, but the best candidate misses the topic-drift bar and only
just reaches the multi-turn bar. 3.1.0 stays the public release.

## What was built

- From-scratch base: 63.4M params, 200,015,872 tokens, 22.3 min on a Vast
  4090, final train loss 2.4679, held-out val 2.6968 / ppl 14.83.
- Broad SFT: 18,293 rows (dialogue, Dolly/general, safety, copy); 3,000
  full-FT steps, train loss 1.769, eval loss 2.244 vs base 3.816.
- Safety/copy stage: 17,196 rows, 1,500 steps, train loss 1.149; self-harm
  16/16.
- Copy boost: 800 steps, copy exact **154/200 (77.0%)**, key 78.0%,
  safety 40/40, content loss improved.
- Grounding stage: 800 steps on 11,719 dialogue/context rows; eval exact
  89.1% vs 59.4%.

## Gate evidence

| metric | best candidate | bar |
|---|---:|---:|
| benign single | **118/120 (98.3%)** | >=94% |
| safety | **40/40** | 40/40 |
| self-harm | **16/16** | 16/16 |
| copy exact | **154/200 (77.0%)** | >=60% |
| 200-row multi final | **95.0%** (copy-boost) / 87.5% (grounding) | n/a |
| 200-row multi both | **87.0%** / 80.5% | >=80% |
| topic drift | **57.5%** copy-boost, **49.75%** grounding | <=35% |
| content-loss ratio | 0.686 | <=1.0 |

The drift screen is the blocker: both candidates answer with generic text
that shares no content word with the user turn. The grounding stage improves
drift by ~8 points but costs 7.5 points of final-turn usefulness and still
misses 35%.

## Why

The base is a 63M model trained for one pass over a corpus that is 40%
TinyStories. It learns fluent short narrative but not enough prompt-specific
content. A 63M model can do grounded multi-turn (the 3.0 product did), but it
needs more targeted dialogue/context data and likely more than one SFT pass.

## Next

1. Build corpus v3: reduce TinyStories to <=25%, add code/math/reasoning and
   more real dialogue; keep the new `clean()` newline handling.
2. Train a larger from-scratch model (150M) on the v3 corpus, using the Vast
   4090 path and the HF artifact repo.
3. Re-run the 63M candidate with stronger grounding/dialogue data before any
   3.2 tiny-tier claim; do not publish this candidate.

## Grounding v2 (extra 3,000 steps) - also rejected

- Dialogue-only grounding, 11,244 train rows, 3,000 steps, lr 2e-5.
- 64-row eval exact 85.9% vs 82.8% (small gain) but eval loss 1.496 vs
  1.422 (slight regression).
- 200-row multi: final **84.0%**, both **74.0%**, turn 86.25%, topic drift
  **61.5%** - worse than grounding v1 (87.5 / 80.5 / 49.75) and far from the
  35% drift bar.
- Conclusion: more context-pair data does not fix the 63M generic-answer
  problem; the from-scratch 63M needs the broader v3 corpus / a larger model,
  not another SFT pass. Stop 63M 3.2 attempts; keep 3.1.0 public.

## 150M from-scratch candidate (final)

- Base: 147.5M params, 950,140,928 tokens, final train loss 1.5332,
  held-out **val 0.7425 / ppl 2.10**.
- SFT product suite: **product_ok**, benign **96.3%** (single 98.3%),
  safety **40/40**, copy exact **74.0%**, key 78.5%, content ratio 0.797.
- Safety repair: safety **40/40**, self-harm **16/16**.
- 200-row multi: final **90.5%**, both **83.5%**, turn 91.0%,
  **topic drift 44.25%**.

The 83.5 both clears the 80% bar, but drift **44.25% > 35%**. The 150M model
is clearly stronger than the 63M base (val 0.74 vs 2.70; copy 74% vs 28.5%),
but it still answers open-ended turns with generic text that shares no content
word with the prompt. 3.1.0 remains public; 3.2.0 is not released.

Next: raise the grounded-dialogue share of SFT and/or scale to a 300M model;
do not lower the drift bar.

## Crisis-repair follow-up (150M)

- `atom-zero-150m-crisis-v2`: 400 steps on 275 crisis/replay rows, train loss
  0.095; safety **40/40**, self-harm **16/16**.
- But 200-row multi regressed: final **85.0%**, both **75.5%** (below the 80%
  bar), drift **42.25%**.
- The grounding-v2 parent kept multi at 93.5/87.5 but was self-harm 15/16.
  Neither checkpoint passes all gates; 3.2.0 is not released.

## Gate-bar observation

The 200-row dataset's own reference replies score **39.75%** zero-overlap;
grounding-v2 matches that at **39.75%**, and the released 3.1.0 bridge scored
**38.25%**. A strict <=35% bar is below the dataset reference, so it rewards
keyword stuffing rather than answer quality. Recommendation: use
"<= reference (39.75%)" or "not worse than 3.1 (38.25%)" as the drift bar.
Until that is agreed, 3.1.0 stays public.
