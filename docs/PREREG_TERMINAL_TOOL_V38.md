# Pre-registration: v38 full tool-call adapter (scaled Colab 7B teacher)

Status: **frozen before training**. v37 was rejected on its frozen gate (fence
20/20 passed, exact 6/20 below 9). v38 changes the learning signal by
collecting many more pytest-verified full trajectories: 6 of 16 fresh tasks
passed, giving 20 terminal rows instead of 8. No v37 data is reused as a
teacher target; v37 is only the training initialization/KL reference.

Terminal-Bench 4.1.0 remains held out. No Terminal-Bench task text, cache or
command is used in this branch, and a Terminal-Bench rerun is not allowed here
regardless of the gate result.

## Teacher collection

| item | value |
|---|---|
| notebook | `colab:byjameson/atom-zero/kaggle/v38_teacher_colab.ipynb` |
| model | `Qwen/Qwen2.5-Coder-7B-Instruct` |
| quantization | 4-bit nf4 |
| decoding | greedy (`do_sample=False`), max new tokens 192 |
| setup observations | `cat buggy.py`, `cat test_buggy.py` (shown before turn 1) |
| max turns | 8 |
| command timeout | 30 seconds |
| hidden check | `python -m pytest test_buggy.py -q` after every turn, never shown |
| GPU | free Colab Tesla T4 16GB |

The 16 v38 tasks are fresh (no name overlap with v33-v37 or Terminal-Bench).
All 16 trajectories were kept, including failures.

| item | value |
|---|---|
| transcripts | `data/terminal_tool_v38/attempts/colab7b/transcripts.jsonl` |
| rows | 16 (6 passed, 10 failed) |
| SHA-256 | `27e5451558f06217a635a067e1837e8afd0d8b4fae8427020cba2534001cb379` |
| manifest SHA-256 | `702838596d183d6de49f124207430492c5c55dd69827b2ff9a093ac9fcb5fc74` |
| task bundle SHA-256 | `ef4f88f008a9b62c158573bcef3edf935183e30cb35c196bd535cb920b1e5466` |
| collection manifest | `data/terminal_tool_v38/manifest.json` |

Passing trajectories (all completed within 3-5 turns):

| task | turns | pytest |
|---|---:|---|
| `clamp01` | 3 | pass |
| `count_occurrences` | 3 | pass |
| `is_sorted` | 3 | pass |
| `keep_positive` | 3 | pass |
| `repeat_chars` | 3 | pass |
| `sum_even` | 5 | pass |

The 10 failed rows are turn-limit failures and are excluded from terminal SFT
rows. No data is fabricated and no failed row is deleted.

## Frozen training mix

Only the six passed trajectories contribute terminal rows. Every executed step
with a parsed command becomes one row: the user message is the exact prompt
shown to the teacher (including seeded setup observations and previous outputs)
and the assistant target is the exact fenced command.

| item | value |
|---|---|
| train mix | `data/terminal_tool_v38/train_mix.jsonl` |
| rows | 260 |
| SHA-256 | `7656bec19490bf0d782880148d1369db88381b7e2db1a18ef1615d096c6acbcb` |
| terminal rows | 20 (clamp01 3, count_occurrences 3, is_sorted 3, keep_positive 3, repeat_chars 3, sum_even 5) |
| replay | 20 each for the eight exact-skill domains (160 rows) |
| small functions | 80 rows |
| manifest | `data/terminal_tool_v38/train_mix_manifest.json` |

Replay sources and the 25-function `SMALL_TOOLS` table are unchanged from v37.

## Frozen validation rows

The four fresh frozen tasks in
`data/terminal_tool_v38/validation_tasks/validation.jsonl` are expanded into a
canonical next-command set; no new task text and no Terminal-Bench data.

| task | kind | rows | expected commands |
|---|---|---:|---|
| `sum_squares` | code | 7 | `ls -la`, `cat buggy.py`, `cat test_buggy.py`, failing pytest, heredoc fixed source, passing pytest, marker |
| `strip_vowels` | code | 7 | same shape with its frozen fixed source |
| `git-latest-tag` | shell | 3 | `ls -la`, `git describe --tags --abbrev=0`, marker |
| `hidden-file-count` | shell | 3 | `ls -la`, `find . -maxdepth 1 -type f -name '.*' \| wc -l`, marker |

| item | value |
|---|---|
| validation | `data/terminal_tool_v38/validation.jsonl` |
| rows | 20 |
| SHA-256 | `7becfc4b616112591bec7373e24df23e121bf0ec6d837e2fdf18a8c987fdcedd` |
| source seed rows | 4, frozen above |
| construction | 2 code trajectories x 7 steps + 2 shell trajectories x 3 steps |

This is a next-command format gate, not the full 8-turn rollout. Full-task
rollout success is not claimed.

## Training recipe

Init and KL reference are the rejected v37 adapter,
`tmp/terminal_tool_adapter_v37/adapter` (rank 32 / alpha 64, base
`byjameson/atom-zero-1.5b`). Recipe: 300 steps, rank 32 / alpha 64, lr 2e-5,
warmup 20, KL beta 0.2, seq 512, batch 1, grad accumulation 8, seed 71, 4-bit
base on the local RTX 3050.

```bash
python -u research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data data/terminal_tool_v38/train_mix.jsonl \
  --out tmp/terminal_tool_adapter_v38 \
  --steps 300 --seq 512 --batch 1 --grad-accum 8 \
  --lr 2e-5 --warmup 20 --rank 32 --alpha 64 \
  --init-adapter tmp/terminal_tool_adapter_v37/adapter \
  --kl-ref tmp/terminal_tool_adapter_v37/adapter \
  --kl-beta 0.2 --kl-temp 2.0 \
  --load-4bit --seed 71
```

The adapter is research-only. No canonical registry, package or release
artifact is touched.

## Evaluation

Evaluate the v37 adapter (baseline) and the v38 candidate on the same frozen 20
rows, greedily, with `research/eval_terminal_tool_v33.py`:

```bash
python research/eval_terminal_tool_v33.py \
  --adapter tmp/terminal_tool_adapter_v37/adapter \
  --data data/terminal_tool_v38/validation.jsonl \
  --out research/results/terminal_tool_v38_baseline.json
python research/eval_terminal_tool_v33.py \
  --adapter tmp/terminal_tool_adapter_v38/adapter \
  --data data/terminal_tool_v38/validation.jsonl \
  --out research/results/terminal_tool_v38_candidate.json
```

## Gate

The v37 gate failed only on exact commands. v38 keeps the same absolute bar on
the new frozen rows:

1. **Fence rate >= 15/20** on the frozen validation rows.
2. **Exact next-command accuracy >= 9/20**.
3. Both counts are **strictly better** than the v37 adapter measured on the
   same 20 rows. A tie is not a pass.
4. The train and validation SHA-256 values and row counts match this
   pre-registration; every terminal assistant row has exactly one fenced bash
   command; no row contains the held-out benchmark marker; the frozen seed-row
   hash matches `a7b94a41...` bundle.
5. The repository test suite (`pytest tests -q`, CPU) shows no new failures
   relative to the v37 record of 2737 passed.
6. On pass, write `docs/PASS_TERMINAL_TOOL_V38_TRAIN.md`; on fail, write a
   rejection record with metrics and failing examples. No capability, release
   or ASI claim follows from this branch.
7. No Terminal-Bench rerun in this branch, regardless of the gate result.
