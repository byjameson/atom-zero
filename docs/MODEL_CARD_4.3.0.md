# Atom Zero 1.5B Code LoRA (4.3.0)

This is a code LoRA adapter for the Atom Zero 1.5B bridge model. It is a
research/product candidate, not a general coding model and not an ASI claim.

## Base and adapter

- Base: `byjameson/atom-zero-1.5b`
- Adapter: this repository (seed 13, rank 16, alpha 32, 600 steps)
- Architecture: Qwen2-family 1.5B, 8k/32k tokenizer as shipped with the base

## Training

- Data: 9,949 rows = 8,532 Python code/instruction rows (CodeFeedback +
  MBPP) + 1,417 MBPP/repair rows.
- Format: file-fix prompts (`Fix this Python file ... File: buggy.py ...
  Test failure: ...`) and instruction-code pairs.
- LoRA: rank 16, alpha 32, lr 1e-4, 600 steps, seq 512, batch 1,
  grad-accum 8, seed 13/17/23.
- No OOD MBPP 11-40 task was used for training.

## Evaluation

Deterministic pipeline: read the target and tests, the model writes the full
file, `python -m pytest test_buggy.py -q` runs in the sandbox. The OOD split
is MBPP task IDs 11-40 (excluded from training). Fresh is the six held-out
agent tasks.

| Seed | OOD MBPP 11-40 | Fresh | valid/clean/patch | Tool gate |
|---|---|---|---|---|
| 13 | 9/30 | 4/6 | 30/30, 30/30, 30/30 | pass |
| 17 | 11/30 | 4/6 | 30/30, 30/30, 30/30 | pass |
| 23 | 5/30 | 5/6 | 30/30, 30/30, 30/30 | pass |

The published adapter is seed 13 (9/30). Seeds 17 and 23 were trained with
identical settings and evaluated as merged checkpoints to test replication.

Post-release generalization check on **MBPP 41-70**, a split never used for
training or recipe selection: seed 13 scores **10/30**
(`mbpp_43,44,51,52,53,58,62,64,65,66`), mbpp clean/patch **30/30**. It is
reported separately because it was run after 4.3.0 shipped.

The 287M 6B-pretrain SFT line scores 0-1/30 on the same OOD split; the
code-specialized 1.5B control scores 8/30. All three seeds exceed the 287M
baseline and pass the tool gate; two also exceed the Qwen control. That is the
basis for 4.3.0.

## Usage

```python
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

base = "byjameson/atom-zero-1.5b"
adapter = "byjameson/atom-zero-1.5b-code-lora"
tok = AutoTokenizer.from_pretrained(base, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(
    base, torch_dtype="float16", device_map="auto", trust_remote_code=True)
model = PeftModel.from_pretrained(model, adapter, subfolder="adapter")
```

Use the file-fix prompt shape and run the tests; do not trust generated code
without executing it.

## Release

- PyPI: <https://pypi.org/project/atomzero/4.3.0/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v4.3.0>
- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-430-the-first-coding-gain-that-survived-three-seeds-2n1m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-1.5b-code-lora>

## Limitations

- 5-11 of 30 OOD MBPP tasks across three seeds; this is a small,
  benchmark-specific gain.
- 1.5B capacity, 512-token generation; long or multi-file programs are out of
  scope.
- Trained on public Python code/instructions; license and provenance of the
  base and data apply.
- No ASI/RSI claim; no evidence of recursive self-improvement.
