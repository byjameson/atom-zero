# Atom Zero 4.3.0: the first coding gain that survived three seeds

Atom Zero is a small local model project. Until now it could chat, copy
records, answer from local documents and run a human-gated coding loop, but it
could not pass held-out coding tasks. Every "coding" number we had was either
in-distribution or measured through a broken harness.

4.3.0 changes that. A 1.5B code LoRA passes **9/30, 11/30 and 5/30** on
held-out MBPP tasks across three seeds, with real pytest execution and a
deterministic file-fix pipeline. It is small and benchmark-specific. It is also
the first Atom Zero coding result that replicated.

## The embarrassing part: the harness was lying

We audited the test/training harness before spending another GPU hour. Five
bugs mattered:

1. **The GPU eval scripts never installed pytest.** The generated file could
   be perfect, but `pytest` was missing, so every task counted as a failure.
   Several old 0/30 rows were artifacts, not model failures.
2. **Prompt drift.** The SFT models were trained on a file-fix prompt
   (`Fix this Python file ... File: buggy.py ... Test failure: ...`), but the
   dense and HF proposers sent "Write a Python function ...". The models were
   being tested out of distribution by accident. Prompt construction now lives
   in one module, `research/code_prompts.py`.
3. **The eval reader deleted the task field.** `eval_code_sft_fixed` read rows
   with a helper that dropped `task`, so a task-preserving JSONL reader was
   added.
4. **`shlex.split` broke Windows paths.** `C:\...\python.exe` was split as a
   POSIX string. The controller now uses platform-aware splitting.
5. **The two-model tool policy could finish without calling the code model.**
   That is a tool-policy confound, not a coding result. Fair tests use
   `--policy pipeline` or `--policy dense-pipeline`.

We added 11 contract tests for prompt format, scripted patch/test pass-fail,
report summaries, data splits, pytest installation in eval scripts and the
release gate. The full VM suite is **2042 passed, 4 skipped, 0 failed**.

## What the corrected numbers say

The 287M 6B-token pretrain line is exhausted for OOD coding:

| model (287M) | MBPP 11-40 OOD |
|---|---:|
| base | 0/30 |
| old MBPP SFT | 0/30 |
| 8k CodeFeedback SFT | 0/30 |
| repair SFT | 0/30 |
| soup | 0/30 |
| mix + teacher distill | 1/30 |

In-distribution the mix reaches 12/82, but that does not transfer. The
code-specialized Qwen2.5-Coder-1.5B control scores **8/30** on the same
split, which proves the task and harness are solvable at 1.5B.

## The 4.3.0 candidate

We trained a rank-16 LoRA on the Atom Zero 1.5B bridge model:

- 9,949 rows: 8,532 Python code/instruction rows plus 1,417 MBPP/repair rows.
- 600 steps, sequence 512, batch 1, grad-accum 8, lr 1e-4.
- File-fix prompts, real pytest in the sandbox.
- MBPP task IDs 11-40 are excluded from training.

| seed | OOD MBPP 11-40 | fresh 6 | valid/clean/patch | tool gate |
|---|---:|---:|---|---|
| 13 | **9/30** | 4/6 | 30/30, 30/30, 30/30 | pass |
| 17 | **11/30** | 4/6 | 30/30, 30/30, 30/30 | pass |
| 23 | **5/30** | 5/6 | 30/30, 30/30, 30/30 | pass |

All three seeds beat the 287M best (1/30), and two beat the 1.5B Qwen control
(8/30). The 2-of-3 seed rule is satisfied 3/3. The released adapter is seed
13.

## What this is not

- Not a general coding model. 5-11 of 30 MBPP tasks is a narrow, benchmark-
  specific gain.
- Not a 6B coding claim. The final 6B checkpoint is unchanged; this is a 1.5B
  adapter.
- Not an ASI or recursive-self-improvement claim. There is no evidence for
  that, and the project does not make the claim.
- Generated code is never trusted without execution. The release pipeline runs
  the tests before counting a pass.

## Try it

```bash
pip install atomzero==4.3.0
```

Base model: `byjameson/atom-zero-1.5b`
Adapter: `byjameson/atom-zero-1.5b-code-lora`

```python
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

base = "byjameson/atom-zero-1.5b"
adapter = "byjameson/atom-zero-1.5b-code-lora"
tok = AutoTokenizer.from_pretrained(base)
model = AutoModelForCausalLM.from_pretrained(base, torch_dtype="float16")
model = PeftModel.from_pretrained(model, adapter, subfolder="adapter")
```

Feed the file-fix prompt shape and run the generated file's tests. The model
card and release notes list the exact evaluation commands.

The next step is a code-aware pretrain or a 7B teacher, not more 287M SFT.
Atom Zero is independent and measured in public; the honest limit is part of
the release.

- GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.3.0
- PyPI: https://pypi.org/project/atomzero/4.3.0/
- Model: https://huggingface.co/byjameson/atom-zero-1.5b-code-lora
- Evidence: https://github.com/byjameson/atom-zero/blob/main/docs/GATE2_EVIDENCE.md
