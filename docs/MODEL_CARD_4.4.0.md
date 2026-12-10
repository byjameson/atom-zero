# Atom Zero 1.5B Code LoRA v2 (4.4.0)

Status: **released.** This is a code adapter on the Atom Zero 1.5B bridge
model, not a general coding model and not an ASI claim.

## Base and adapter

- Base: `byjameson/atom-zero-1.5b`
- Adapter: `byjameson/atom-zero-1.5b-code-lora-v2` (seed 23, published)
- LoRA: rank 32, alpha 64, 1,200 steps, seq 512
- Adapter weights: 147,770,496 bytes
- Trainable parameters: 36,929,536 (2.34% of 1.58B)

## Training

- Data: 21,849 rows = ≈20.1k CodeFeedback Python + 732 MBPP file-fix rows
  (IDs 101-974) + 1,417 mutation-repair rows.
- File-fix prompt, real pytest, no OOD MBPP 11-40 / 41-70 / 71-100 rows.
- Seeds 13/17/23, identical recipe; all three seeds passed the 10/28 clean bar
  before release.

## Evaluation

Deterministic `--policy pipeline`, file-fix prompt, real `pytest`.
OOD-A is MBPP 11-40; OOD-B is MBPP 41-70. OOD-B **clean** removes the audited
leaked tasks 49 and 67 (`docs/OOD_CONTAMINATION.md`).

| seed | OOD-A | OOD-B raw | OOD-B clean | fresh 6 | tool gate |
|---|---:|---:|---:|---:|---|
| 13 | 11/30 | 14/30 | **13/28** | 5/6 | pass |
| 17 | 6/30 | 19/30 | **18/28** | 4/6 | pass |
| 23 | **12/30** | 15/30 | **13/28** | 5/6 | pass |

4.3.0 baseline: OOD-A **9/30**, OOD-B **10/30** (clean 10/28), fresh 4/6.
Seed 23 is published because it has the best OOD-A, matches seed 13 on clean
OOD-B and fresh, and passes the tool gate; seed 17 regresses OOD-A to 6/30.
Raw OOD-A is 11/30, 6/30, 12/30; excluding the audited MBPP 30 CodeFeedback
leak, clean OOD-A is 11/29, 6/29, 12/29. The 4.4 gate was clean OOD-B 3/3.

## Usage

```python
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

base = "byjameson/atom-zero-1.5b"
adapter = "byjameson/atom-zero-1.5b-code-lora-v2"
tok = AutoTokenizer.from_pretrained(base)
model = AutoModelForCausalLM.from_pretrained(base, torch_dtype="float16")
model = PeftModel.from_pretrained(model, adapter)
```

Feed the file-fix prompt shape and run the generated file's tests.

## Limitations

- 12/30 OOD-A and 13/28 clean OOD-B; small, benchmark-specific.
- 1.5B, 512-token generation; multi-file programs are out of scope.
- Two canonical MBPP solutions were found in the 20k corpus; the clean score
  removes their tasks and is the gate number.
- No ASI/RSI claim; no recursive self-improvement evidence.
