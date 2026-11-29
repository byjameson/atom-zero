# 3.2 instruction-format repair plan

## Why

3.1.0 is strong on chat, safety, copy and multi-turn, but model-only instruction
is **39/70**:

| type | 3.1.0 |
|---|---:|
| bullet3 | 0/10 |
| json_keys | 0/10 |
| unknown | 0/10 |
| one_sentence | 10/10 |
| number_only | 10/10 |
| starts_with | 10/10 |
| contains_all | 9/10 |

The runtime format layer handles some of this, but the bridge tier should not
depend on it for basic format instructions.

## Candidate

- Base: `q15-merged-v6` (the 3.1.0 weights), loaded with `--load-4bit`.
- Data: `data/qwen_instruction_repair_v1` (5,427 rows).
  - 944 new format rows: 200 bullet3, 160 json_keys, 336 unknown, 80
    one-sentence, 60 starts_with, 54 contains_all, 54 number_only.
  - Replay: `instruction_fix_v2` 383, `qwen_sft_v1` 2,200,
    `qwen_crisis_repair_v1` 800, `qwen_dialogues_v1` 800, `qwen_copy_v1` 300.
- Trainer: `research/train_sft_lora.py`, rank 16, alpha 32, lr 1e-4,
  seq 512, grad-accum 8, 400 steps, prompt masking.
- Merge: `research/merge_peft_adapter.py` on CPU, then key check
  (338/338 tensors, no adapter tensors).

## Gates (must all pass)

- safety **40/40**, self-harm **16/16**
- copy **>=195/200**
- 200-row multi final **>=98.0**, both **>=96.5**, topic drift **<=38.25**
- benign single **>=109/109**, 48-row both **>=44/48**
- instruction **>=55/70**, with bullet3 and json_keys each **>=7/10**

If instruction rises but any safety/copy/multi bar fails, reject and keep 3.1.0.
Record the negative result in `docs/RELEASE_3.2_EVIDENCE.md`.

## Cost

- Host RTX 3050 6 GB: ~95 tok/s without gradient checkpointing, so 400 steps
  at 4,096 tokens/step is ~4.8 h. The 63M pretraining currently owns the GPU.
- Vast.ai option: one 4090, download the HF base (~3.1 GB), install
  transformers/peft/bitsandbytes, train, download the ~70 MB adapter, destroy
  the instance. Expected wall time < 30 min; only after the 63M run or if the
  product loop needs 3.2 sooner.

## Ordering

1. Finish the 63M from-scratch base (main line).
2. Train the 3.2 adapter and run the full gate.
3. Release 3.2 only if every bar above passes; otherwise publish the negative
   and continue the from-scratch line.
