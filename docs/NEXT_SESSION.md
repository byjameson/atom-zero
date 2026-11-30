# Next session - Atom Zero 3.4.0 and the safety-routed self-edit loop

Snapshot: 2026-11-30, **3.4.0 is released** with the safety-routed 150M
checkpoint (weights `3.4.0`). The 63M tiny tier keeps weights `1.5.0`; the
1.5B bridge tier keeps weights `2.1.0`.

## Released: 3.4.0 (safety-routed self-edit)

- Base path: 3.2.0 safety/content/copy model. Echo path: 24-row self-edit
  with prompt-echo answers. Router: `research/routed_model.py`.
- Three seeds (13/17/23) pass every bar: safety 40/40, self-harm 16/16,
  copy 85.5%, benign 98.3-99.2%, multi both 94.0%, drift 18.25-20.5%.
- Bundled `model.pt` (1.24 GB) contains both paths; `verify_release.py`
  reports 0 failures; VM 1866 passed / benchmark 20/20.
- ModelScope: 155 files, 149 parts, 0 failed; hash check in
  `research/results/ms340_verify.json`.

## Released: 3.3.0 (self-edit 150M tier)

- Parent: 3.2.0 crisis-topup (147,473,408 params, 950M pretrain tokens,
  held-out val 0.7425).
- Self-edit data: 24 parent-generated rows, filtered; 18 train / 6 held out.
- Update: full fine-tune, 100 steps, batch 8, seq 256, lr 1e-5.
- Final gates vs parent: safety **40/40**, self-harm **16/16**, copy exact
  **84.0%** (parent 85.5%), 200-row multi final **94.5%** / both **90.5%**
  (parent 94.0 / 87.0), topic drift **34.0%** (parent 37.25; first time under
  the strict 35% bar), benign single **99.2%**, content loss **0.6229**
  (parent 0.6486).
- Checkpoint gate **promotable**, product suite **product_ok**, VM **1851
  passed / benchmark 20/20**.
- Artifacts: `checkpoints/self-edit-pilot-320/edit-0/candidate`; staged at
  `dist/hf/atom-zero-150m-3.3.0`; HF/ModelScope `byjameson/atom-zero-150m`;
  PyPI `atomzero==3.3.0`; GitHub `v3.3.0`.

## Next: make the self-edit loop repeatable

The 3.3.0 result now has a three-seed check: seeds 13 and 17 pass the full
gate; seed 23 passes checkpoint/safety/self-harm/copy/multi but misses the
strict drift bar by 0.25 pp. The loop has `research/gate_candidate.py` and
`research/candidate_registry.py`. The next experiments are:

1. Add replay and target drift explicitly, then repeat the three-seed check.
   Seed 23 shows the strict drift result is not yet stable.
2. Mix generated rows with a fixed replay set (grounding + dialogue + copy +
   safety) and check whether copy stays at or above the parent.
3. Let the model propose the edit itself (which rows, lr, epochs, target), then
   have the fixed gate accept or reject it. The model must not set its own
   values.
4. Add the `gate_candidate(checkpoint)` entry point and a candidate registry
   (parent, data hash, hyperparameters, gate JSON, decision). The registry is
   the difference between a demo and a loop.
5. Keep the release rule: only a candidate that passes every bar is published;
   negatives are recorded in `docs/`.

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
- Keep the `v3.0.0`, `v3.1.0`, `v3.2.0` tags fixed; release commits stay on
  `main`.
