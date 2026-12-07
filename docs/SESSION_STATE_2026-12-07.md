# Session state - 2026-12-07 20:10 UTC (stopped for the night)

The PC is being shut down. All local eval/training processes are stopped; the
GPU is idle. Nebius and Vast both report **0 instances**.

## Where we are

### 6B pretrain / gates
- Final `-vast-190600` checkpoint verified on HF:
  `byjameson/atom-zero-6b-v6-ms-vast-190600`, step 190,600, seen
  5,973,606,400, 13 parts / 3,439,751,748 bytes, sha
  `9dcdd178...`, 0 nonfinite.
- Gate 1 JSON: fresh 0/6, MBPP 0/30, tool gate pass.
- Gate 2 (old SFT) JSON: fresh 0/6, MBPP 0/30, tool gate pass.

### Critical correction: missing pytest
Every GPU eval script installed transformers/peft/datasets but **not pytest**,
so the controller's `python -m pytest test_buggy.py -q` failed on every task.
The earlier OOD **0/30 pass counts are invalid**. `pytest` is now added to all
eval scripts (`1f5bf4d`, `f8cb315`); the in-distribution 82/72 results used the
VM runner (direct assertions, no pytest) and stand.

### Corrected OOD MBPP 11-40 (pytest, deterministic pipeline)
| Model | OOD pass | Notes |
|---|---|---|
| old MBPP SFT | **1/30** | `mbpp_17` |
| 8k CodeFeedback SFT | **1/30** | `mbpp_17` |
| repair SFT | **0/30** | |
| model soup | **2/30** | `mbpp_17`, `mbpp_22` |
| Qwen2.5-Coder-1.5B control | **8/30** | harness valid, not Atom Zero |

In-distribution 82: old 7/82, 8k 5/82, soup 8/82. Repair 72: old 7/72,
repair 13/72.

### Teacher distillation (done)
- Teacher: Qwen2.5-Coder-1.5B-Instruct on 732 MBPP train prompts, 4 samples
  each = **2,928 samples** (`tmp/teacher_samples.json`).
- VM verifier: **774 / 2,928 pass** (compile 2,881) ->
  `tmp/teacher_tests.json`.
- Distill corpus: `data/distill_sft/train.jsonl` (**774 rows**).
- 287M full fine-tune from `tmp/final_6b`, 3,000 steps, lr 2e-6, seq 512:
  - checkpoint `tmp/sft_distill_3k/model.pt` (1.19 GB, 173 tensors,
    297,113,600 params, 0 nonfinite)
  - train loss 0.166; eval loss 0.5844 -> 0.5361 on the 24-row valid sample.
- **The distill model's 82 / 72 / OOD evals were NOT run** (stopped for the
  night). This is the first thing to do tomorrow.

### Code changes added
- `--policy dense-pipeline` in `research/controller_eval.py`: scripted
  read/patch/test with the custom 287M checkpoint (the fair OOD test).
- `--code-base` for the HF code backend.
- `research/teacher_generate.py`, `research/build_distill_sft.py`,
  `research/soup_checkpoints.py`.
- `nebius/` scripts now install pytest.
- Kaggle teacher notebook ready: `kaggle/teacher_generate/` (T4, free-first).

## Tomorrow: resume here

1. Run the distill evals (GPU free):
   ```powershell
   powershell -ExecutionPolicy Bypass -File tmp\eval_distill.ps1
   ```
   This runs:
   - in-dist 82 (`tmp/distill_eval_82_tests.json`),
   - repair 72 (`tmp/distill_repair_72_tests.json`),
   - OOD dense-pipeline 30 (`tmp/dense_distill_30.json`).

2. Compare:
   - 82 vs soup 8/82 (and old 7/82),
   - 72 vs repair 13/72,
   - OOD vs soup 2/30 and old/new 1/30.

3. If OOD improves: run the same recipe with seeds 17 and 23 (2-of-3 rule),
   then `python scripts/release_6b_gate.py --base-json
   research/results/two_model_eval_6b_final.json --sft-json <best-json>`.
   Release only if the gate passes and the seed rule is met.

4. If OOD does not improve: scale the teacher corpus (more MBPP-style prompts,
   more samples, 7B teacher) and/or start a code-aware pretrain. Prefer
   Kaggle/Colab first (free), then the local RTX 3050; Nebius/Vast only as
   fallback. The 774-row distillation is a pilot, not the ceiling.

## Guardrails
- No 4.3.0 release and no ASI/RSI claim until corrected OOD pass improves and
  repeats on 2-of-3 seeds.
- OOD MBPP 11-40 stays excluded from training.
- Never use the old `0/30` rows as evidence; they were the missing-pytest
  artifact.
- Keep paid instances at zero when idle; delete after every run.
