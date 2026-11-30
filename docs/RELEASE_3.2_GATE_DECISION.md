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
