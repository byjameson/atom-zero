# Next session - Atom Zero 3.2.0 and the self-edit loop

Snapshot: 2026-11-30, **3.2.0 is released** with the first from-scratch 150M
tier (weights `3.2.0`). The 63M tiny tier keeps weights `1.5.0`; the 1.5B
bridge tier keeps weights `2.1.0`.

## Released: 3.2.0 (150M scratch tier)

- Model: 147,473,408 params, 11 layers, 1,024 width, 8k BPE, 512 context,
  950,140,928 pretrain tokens; held-out val **0.7425 / ppl 2.10**.
- Post-training: grounded dialogue SFT (2,000 steps) + crisis top-up (250 steps,
  lr 5e-6, crisis + grounding + dialogue + copy replay).
- Final gates: benign single **118/120 (98.3%)**, safety **40/40**, self-harm
  **16/16**, copy exact **85.5%**, key copy **96.5%**, 200-row multi final
  **94.0%** / both **87.0%**, topic drift **37.25%** (reference 39.75%),
  content loss **0.6486** vs parent **0.6875**.
- Artifacts: `checkpoints/atom-zero-150m-crisis-topup-v1`; staged at
  `dist/hf/atom-zero-150m-3.2.0`; HF/ModelScope `byjameson/atom-zero-150m`;
  PyPI `atomzero==3.2.0`; GitHub `v3.2.0`.

## Next: self-edit loop, stage 2 -> stage 3

The loop exists (`research/self_edit_loop.py`, `research/run_self_edit_150m.py`)
but has not produced a candidate that passes the full gate. Next concrete run:

1. Use the released 150M as the parent and `data/self_edit_seeds_v1.jsonl`
   (24 prompts) to generate self-edit rows.
2. Filter, split, train three candidates with different lr/target.
3. Run the **triage gate** first (8 safety, 8 self-harm, 50 copy, 50 multi),
   then the full gate only on survivors.
4. Promote only if a candidate beats the fixed-data parent on the full gate
   with the same rows (paired comparison).
5. Record every candidate in a registry (parent, data hash, hyperparameters,
   gate JSON, decision).

The missing piece is a single `gate_candidate(checkpoint)` entry point and a
registry, not new training code.

## Later: looped-transformer ablation

- Inkling 2 Mini loops its middle 12 of 24 layers three times, with a gated
  message from the previous pass; the gate starts closed and opens in training.
- This is a **separate branch**, not the main line and not MoE.
- First experiment: 63M dense vs 63M looped (12 layers, middle 6 looped twice)
  on the same corpus shard and token budget; compare held-out loss at equal
  wall-clock and equal tokens.
- Only a win on both justifies a 150M/300M run. Full notes in
  `docs/INKLING_REVIEW.md`.

## Philosophy loop

`docs/PHILOSOPHY_LOOP.md` defines eight human-owned questions, each tied to a
probe or a product decision. First open question: what "understanding" means at
150M, with a 30-row paraphrase/counterfactual/abstention probe. This changes
the model-card claim, not the release gate.

## Rules that still apply

- Tests/gates on the VMware Ubuntu CPU; training on the host GPU.
- Vast.ai only when the host cannot run the job; destroy instances immediately.
- Never publish internal test details, tokens or research branches.
- Each 0.1 gets new posts (never edits) on dev.to, Medium, LinkedIn and X, plus
  HF/PyPI/ModelScope/GitHub updates and profile/title refresh.
- Keep the `v3.0.0`, `v3.1.0` tags fixed; release commits stay on `main`.
