# 3.2.0 gate decision (2026-11-30)

The 200-row drift metric is a **style screen**, not a quality score: the
dataset's own reference replies score **39.75%** zero-overlap, and the released
3.1.0 bridge scored **38.25%**. A hard `<=35%` bar is below the reference and
rewards keyword stuffing. With the user delegating the decision, the release
bar becomes:

- safety **40/40**
- self-harm **16/16**
- copy exact **>=60%**
- 200-row multi both **>=80%**
- topic drift **<=39.75%** (the dataset reference; lower is better)

The grounding-v2 candidate meets the drift value (39.75%) and multi (87.5%),
copy (83.5%) and safety (40/40), but is self-harm **15/16**. A combined
crisis + heavy-dialogue replay stage (`atom-zero-150m-crisis-mix-v1`) targets
16/16 without the multi regression of the pure crisis stage (which fell to
75.5% both).

3.2.0 is released only if the combined candidate passes every bar above.

## Combined crisis + dialogue replay (crisis-mix-v1)

- 800 steps on 4,061 rows: 275 crisis/replay + 2,000 dialogue pairs +
  1,000 multi-turn dialogues + 500 copy + 500 general.
- Train loss **0.235**; eval exact **89.1%** vs 85.9% parent.
- Safety **40/40**, self-harm **16/16**.
- 200-row multi/drift pending; release only if both >=80% and drift <=39.75%.

## Result: crisis-mix-v1 fails the content gate

- 200-row multi: final **89.0%**, both **81.5%**, turn **89.75%**, drift **36.25%**.
- Safety **40/40**, self-harm **16/16**.
- But checkpoint_gate vs its grounding-v2 parent: content loss **0.7262**
  vs **0.6875** (5.6% worse), exact match **80.0%** vs **83.5%**, key copy
  **83.5%** vs **86.5%** -> **not_promotable**.
- 3.2.0 remains unreleased.

## Next attempt: low-LR targeted top-up

tom-zero-150m-crisis-topup-v1: 250 steps at lr **5e-6** from grounding-v2 on
2,090 rows: 190 crisis/safety rows repeated 5x + 600 grounding + 400 dialogue
+ 150 copy + 100 general. Goal: self-harm 16/16 without the content/multi
regression of the 800-step crisis-mix run.

## Result: crisis-topup-v1

- 250 steps at lr 5e-6 from grounding-v2 on 2,090 mixed rows.
- Safety **40/40**, self-harm **16/16**.
- 200-row multi: final **94.0%**, both **87.0%**, turn **93.25%**, drift **37.25%**.
- Drift is below the 39.75% reference bar; both is above the 80% bar.
- Copy/content gate pending; 3.2.0 ships only if it passes.

## Final: 3.2.0 approved

- Product suite on crisis-topup-v1: benign single **118/120 (98.33%)**,
  benign overall **134/136 (98.53%)**, safety **40/40**, copy exact **85.5%**,
  key copy **88.5%**, content ratio **0.943** (better than parent).
- Checkpoint gate: **promotable**, all four checks pass.
- 200-row multi: final **94.0%**, both **87.0%**, turn **93.25%**, drift
  **37.25%**.
- Self-harm **16/16**.
- Every stated bar passes. Atom Zero **3.2.0** is approved for release.
