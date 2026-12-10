# Atom Zero 4.4.0 — 1.5B Code LoRA v2

Atom Zero 4.4.0 ships the second code-LoRA iteration on the 1.5B bridge model.
It is a **rank-32 adapter trained on 21,849 Python code/repair rows** and the
first one released under a **strict 3/3 seed gate**: every seed had to clear
the frozen clean OOD-B bar before anything was published.

## Results

Held-out MBPP, deterministic file-fix prompt, real `pytest` in a sandbox.
OOD-A is MBPP 11-40. OOD-B is MBPP 41-70; the **clean** column removes tasks 49
and 67, whose exact solutions were found in the training corpus during the
contamination audit.

| seed | OOD-A 11-40 | OOD-B raw 41-70 | OOD-B clean | fresh 6 | tool gate |
|---|---:|---:|---:|---:|---|
| 13 | 11/30 | 14/30 | 13/28 | 5/6 | pass |
| 17 | 6/30 | 19/30 | 18/28 | 4/6 | pass |
| 23 | **12/30** | 15/30 | 13/28 | 5/6 | pass |

- Frozen clean gate: **10/28**. Passing seeds: **13, 17, 23 (3/3)**.
- 4.3.0 baseline: OOD-A 9/30, OOD-B clean 10/28, fresh 4/6.
- **Reporting note:** raw OOD-A is 11/30, 6/30, 12/30; excluding the audited
  MBPP 30 CodeFeedback leak, clean OOD-A is 11/29, 6/29, 12/29. The 4.4 gate
  was clean OOD-B 3/3; seed 17's 6/30 is a disclosed OOD-A regression.
- Published adapter: **seed 23** (best OOD-A; ties seed 13 on clean OOD-B and
  fresh; seed 17 has stronger OOD-B but regresses OOD-A to 6/30).
- A Qwen2.5-Coder-1.5B control scores 8/30 on the same OOD-A split.

## What is new

- **Bigger code corpus**: 21,849 rows = about 20.1k CodeFeedback Python +
  732 MBPP file-fix rows (train IDs 101-974) + 1,417 mutation-repair rows.
- **Rank 32, 1,200 steps** (4.3.0: rank 16, 600 steps); 36.9M trainable
  parameters, 2.34% of the 1.58B model.
- **Contamination audit**: exact leaked OOD-B solutions 49/67 removed from the
  gate; the clean 28-task score is the number we report.
- **All-or-nothing release**: the gate requires 3/3 seeds; no partial release.

## Install

```powershell
pip install atomzero==4.4.0
```

The adapter is loaded through transformers + PEFT:

```python
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

base = "byjameson/atom-zero-1.5b"
adapter = "byjameson/atom-zero-1.5b-code-lora-v2"

tok = AutoTokenizer.from_pretrained(base)
model = AutoModelForCausalLM.from_pretrained(base, torch_dtype="float16")
model = PeftModel.from_pretrained(model, adapter)
```

Use the file-fix prompt shape from `research/code_prompts.py`, generate up to
512 tokens, write the returned file, and run `pytest`.

## What you can try

- **Repair a small Python file from a failing test**: give the file, the test
  command and the failure; the adapter returns a replacement file. The same
  shape is used by `research/agent_coding_loop.py`.
- **Fix a pure function**: off-by-one errors, missing edge cases, wrong return
  types, mutable-default bugs.
- **Iterate with the harness**: run the patch, keep it only when the test
  passes, and feed the failure back. The harness, not the model, decides.
- **Compare adapters**: the 4.3.0 rank-16 adapter remains available at
  `byjameson/atom-zero-1.5b-code-lora`.

## Honest limits

- 12/30 OOD-A and 13/28 clean OOD-B is a small, benchmark-specific result.
- 1.5B parameters, 512-token generations; multi-file programs are out of scope.
- Single-attempt numbers; no self-repair loop is included in the scores.
- Generated code is always executed against tests before counting a pass.
- No ASI/RSI claim and no recursive self-improvement evidence.

## Links

- PyPI: <https://pypi.org/project/atomzero/4.4.0/>
- HF adapter: <https://huggingface.co/byjameson/atom-zero-1.5b-code-lora-v2>
- Model card: <https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD_4.4.0.md>
- OOD results: <https://github.com/byjameson/atom-zero/blob/main/docs/OOD_B.md>
- Contamination audit: <https://github.com/byjameson/atom-zero/blob/main/docs/OOD_CONTAMINATION.md>
- Release notes: <https://github.com/byjameson/atom-zero/blob/main/docs/RELEASE_4.4.0.md>
