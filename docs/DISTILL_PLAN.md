# Distillation plan (verifier-filtered teacher)

## Why

Every Atom Zero variant is 0/30 on OOD MBPP 11-40. The SFT corpus (732 MBPP
+ 8k CodeFeedback) teaches the format, not the algorithms. A code-specialized
teacher can supply algorithm-level solutions; the VM tests filter out wrong
ones before they become training data.

## Pipeline

1. **Teacher generation** (Nebius H100, `nebius/run_teacher_generate.sh`):
   `research/teacher_generate.py` on `data/mbpp_code_sft/train.jsonl` with
   `--samples 4 --max-new 512`. Start with `Qwen2.5-Coder-7B-Instruct`
   (15 GB, safe); use `Qwen3-Coder-30B-A3B-Instruct` (61 GB) only after the
   7B pipeline is validated.
2. **Verifier filter** (VMware Ubuntu):
   `research/run_mbpp_tests.py` on the teacher samples with
   `data/mbpp_code_sft/tests.json`; keep only `status == pass`.
3. **Build SFT rows**: `research/build_distill_sft.py` joins passing samples
   with the original user prompt; output `data/distill_sft/train.jsonl`.
4. **Train Atom Zero**: `research/finetune_copy_control.py` from the verified
   `tmp/final_6b` pretrain (or the old SFT) on the filtered rows,
   `--max-seq 512`, 3,000-6,000 steps.
5. **Evaluate**: in-distribution 82 + repair 72 with the fixed-512 harness;
   only if those improve, run the OOD MBPP 11-40 controller eval.
6. **Gate**: OOD improvement on 2-of-3 seeds is required before any release.

## Guardrails

- Teacher samples are filtered by the real MBPP assertions, not by the
  teacher's own claims.
- The OOD 11-40 split stays excluded from training.
- No release/ASI claim until the OOD pass improves and the seed rule passes.
- Delete the H100/Nebius instance after the teacher generation; the 7B teacher
  output is a few MB and is copied to the host.
