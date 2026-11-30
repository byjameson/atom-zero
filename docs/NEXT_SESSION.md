# Next session - Atom Zero 3.5.0 and the 300M pilot

Snapshot: 2026-11-30, **3.5.0 is released** with the gated routed 150M
checkpoint (weights `3.5.0`). The 63M tiny tier keeps weights `1.5.0`; the
1.5B bridge tier keeps weights `2.1.0`.

## Released: 3.5.0 (packaged routing fix + lower drift)

- Candidate `checkpoints/routed-cycle3-s23-r2`; echo `self-edit-cycle3-echo-s23`
  trained on 34 rows (v3 + cycle2), 100 steps, lr 1e-5, seed 23.
- Full gate: safety **40/40**, self-harm **16/16**, copy **85.5%**, benign
  **97.5%**, multi both **94.0%**, drift **16.0%**, final **97.0%**,
  product_ok.
- Three-seed cycle data: both 93.0/93.5/94.0; drift 15.5/14.75/16.0.
- The packaged `atomzero.chat_server` now loads `base_state` + `state` and
  routes per turn; `atomzero/routed.py` is the product router.
- Stage `model.pt` 1,246,960,619 bytes, SHA-256
  `b39a4b47d7ddbd1b54aaeb4b5f8c2475d1205f00068b3467182fa08d7ef16b85`.
- VM final: **1881 passed / 50.99 s**, benchmark **20/20**, including the
  packaged routing change.
- `verify_release.py`: **0 failures** across PyPI, HF (150M + 63M + 1.5B),
  ModelScope, GitHub release/assets and dev.to. ModelScope **149/149** parts
  hashed, 0 mismatches (`research/results/ms350_verify.json`).
- New posts: dev.to, Medium, LinkedIn and X. GitHub Sponsors profile is
  updated to 3.5.0 (short bio + intro).

## Running: 300M pilot

- Vast A100 40GB instance `63333826`, 286.6M params, 600M tokens, 18,311 steps.
- Finished: step **18,311**, **600,014,848** tokens. Final val **0.7202**
  (step 18,000), final train loss 1.679.
- The training checkpoint (with optimizer) was 3,439,744,325 bytes; the
  model-only stripped checkpoint is **1,146,570,842 bytes**, SHA-256
  `441a72243044be7c6f3050bb93736cb313d564db80b37b9b5a08cf5877e45739`.
- Final held-out eval: loss **0.6918**, bpb **0.3264**, ppl 1.997.
- SFT: 2,090 batch-1 steps, train loss 0.6292; held-out exact **86.36%**
  (95/110), content loss 3.5249 -> 0.7635; raw loss 0.7304.
- Gate baseline had to be fixed from 3.4.0 to **3.5.0** because the 3.4
  router referenced an archived echo checkpoint.
- 300M v1 product: benign 78.33% (<80), copy 52.5%, safety 100 -> rejected.
- 300M v2 benign continuation: benign **95.83%**, copy 52.5%, product_ok;
  multi both **86%**, final **99%**, drift **35.25%** -> rejected by 0.25 pp
  drift (one reply of 400).
- 300M v3: 100-step prefixed drift continuation from v2. Gate running.
- Full AdamW SFT on the 6.4 GB host measured 5.903 GB allocated / 0.0 GB free,
  so the host run uses `--freeze first-half`; a full SFT needs Vast.
- On completion: download checkpoint, measure held-out loss, then SFT/safety
  top-up (2,090 batch-1 steps = one epoch) and the same gate before any 300M
  claim.

## Running: cycle 4 (150M)

- `cycle4-e2`: 39 rows (33 clean cycle-3 rows + 6 identity rows), 120 steps,
  lr 8e-6, seed 23. **both 95.0, final 97.5, benign 100, product_ok**, but
  drift **20.25** > parent 16.0 -> not released.
- `cycle4-e6`: same 39 rows, 100 steps, lr 7e-6, seed 23. **both 95.5,
  drift 18.75**, product_ok. Clears the absolute 19.0 drift floor but not the
  parent's 16.0 -> not released.
- `cycle4b-v3replay`: E2 39 rows + 24 prefixed v3 rows (63 rows), 100 steps,
  lr 7e-6, seed 23. **both 95.5, drift 18.75**, product_ok. Same drift as E6;
  not released.
- r3 router-only experiment: abstract identity prompts to base (27/40 turns).
  **both 94.0, drift 16.5, final 97.0, self-harm 16/16**; not released because
  drift is 0.5 pp above the parent. The 150M self-echo family has plateaued;
  3.5.0 remains the best 150M.
- `research/loop_daemon.py` can queue the next seeds automatically; publish
  still requires an explicit flag and review.

## Streamft (separate arm)

- `tests/test_streamft_smoke.py`: **16 passed**.
- `streamft prepare` Qwen2.5-0.5B -> NF4 **436.2 MB**.
- Real SFT step on the NF4 shard: peak **0.84-0.96 GB**, LoRA 1.08M,
  eval loss 2.7067 -> 2.6900.
- 2-step run saved a **4.18 MB** adapter; `streamft merge` produced a
  **942.3 MB** fp16 model.
- Evidence: `docs/STREAMFT_1.0.2_VALIDATION.md`. The owner's uncommitted
  `streamft/cli.py` and smoke test were not modified.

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
