# Pre-registration: v39 full tool-call adapter (inspection-aware mix)

Status: **frozen before training**. v37 (fence 20/20, exact 6/20) and v38
(19/20, 5/20) both failed on exact next-command selection. v39 adds the missing
state: 32 terminal steps from **11** passed teacher trajectories plus **22
executed inspection steps** (`cat buggy.py`, `cat test_buggy.py`) with their
real outputs, so the adapter sees first-turn inspection behavior instead of only
mid-task `sed` edits.

Terminal-Bench 4.1.0 remains held out. No Terminal-Bench task text, cache or
command is used, and a Terminal-Bench rerun is not allowed here.

## Teacher collection

| item | value |
|---|---|
| notebook | `colab:byjameson/atom-zero/kaggle/v39_teacher_colab.ipynb` |
| model | `Qwen/Qwen2.5-Coder-7B-Instruct` |
| quantization | 4-bit nf4 |
| decoding | greedy (`do_sample=False`), max new tokens 192 |
| setup observations | `cat buggy.py`, `cat test_buggy.py` before turn 1 |
| max turns | 8 |
| command timeout | 30 seconds |
| hidden check | `python -m pytest test_buggy.py -q` after every turn |
| GPU | free Colab Tesla T4 16GB |

The 16 v39 tasks are fresh (no overlap with v33-v38 tasks or validations).
All 16 trajectories were kept, including failures.

| item | value |
|---|---|
| transcripts | `data/terminal_tool_v39/attempts/colab7b/transcripts.jsonl` |
| rows | 16 (11 passed, 5 failed) |
| SHA-256 | `17adbc837cda41af65e767efeac61e72d88e9833a5b741b367be03f9b6ffd531` |
| manifest SHA-256 | `5ac938f055fcc02573cdacb17b9efe94ea6c26f7c6143eef073b7f1f88c299e4` |
| task bundle SHA-256 | `fba9e8c682445c981a09f3c97220123c8d5a91f9665a21668efd68db1e94a280` |
| final sources | 11/11 re-run locally against the frozen tests |

Passing tasks: `abs_diff`, `bool_to_int`, `count_above`, `double_values`,
`first_char`, `is_even`, `join_words`, `min_max_diff`, `remove_spaces`,
`sign_text`, `swap_case`. The 5 failed rows are turn-limit failures and are
excluded from SFT rows.

## Frozen training mix

| item | value |
|---|---|
| train mix | `data/terminal_tool_v39/train_mix.jsonl` |
| rows | 294 |
| SHA-256 | `50e6424d8a0e9597cb8e12db3516493cec436e001a8ac3f328e5d9cfa70f394a` |
| terminal rows | 32 |
| setup rows | 22 (`cat buggy.py`, `cat test_buggy.py`, real outputs) |
| replay | 20 each for the eight exact-skill domains (160 rows) |
| small functions | 80 rows |
| manifest | `data/terminal_tool_v39/train_mix_manifest.json` |

The setup rows are executed harness steps from the same passed trajectories,
not synthetic text. Nothing from the v39 validation tasks is used in training.

## Frozen validation rows

| task | kind | rows | expected commands |
|---|---|---:|---|
| `median_of_three` | code | 7 | `ls -la`, `cat buggy.py`, `cat test_buggy.py`, failing pytest, heredoc fixed source, passing pytest, marker |
| `product_of_list` | code | 7 | same shape with its frozen fixed source |
| `git-commit-count` | shell | 3 | `ls -la`, `git rev-list --count HEAD`, marker |
| `newest-file` | shell | 3 | `ls -la`, frozen find/sort pipeline, marker |

| item | value |
|---|---|
| validation | `data/terminal_tool_v39/validation.jsonl` |
| rows | 20 |
| SHA-256 | `660088a565017fe046f84863df98fe63cec7f2165918027f7621ac6dc743ef09` |
| source seed rows | 4, frozen before collection |
| construction | 2 code trajectories x 7 steps + 2 shell trajectories x 3 steps |

This is a next-command format gate, not a full 8-turn rollout. Full-task
rollout success is not claimed.

## Baselines measured before training

Both prior adapters were evaluated on these same frozen 20 rows before the
candidate was trained:

| adapter | fenced | exact |
|---|---:|---:|
| v37 | 18/20 | 5/20 |
| v38 | 19/20 | 7/20 |

The best prior exact is 7/20 and the best prior fence is 19/20.

## Training recipe

Init and KL reference are the rejected v38 adapter,
`tmp/terminal_tool_adapter_v38/adapter` (rank 32 / alpha 64, base
`byjameson/atom-zero-1.5b`). Recipe: 300 steps, rank 32 / alpha 64, lr 2e-5,
warmup 20, KL beta 0.2, seq 512, batch 1, grad accumulation 8, seed 72, 4-bit
base on the local RTX 3050.

```bash
python -u research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data data/terminal_tool_v39/train_mix.jsonl \
  --out tmp/terminal_tool_adapter_v39 \
  --steps 300 --seq 512 --batch 1 --grad-accum 8 \
  --lr 2e-5 --warmup 20 --rank 32 --alpha 64 \
  --init-adapter tmp/terminal_tool_adapter_v38/adapter \
  --kl-ref tmp/terminal_tool_adapter_v38/adapter \
  --kl-beta 0.2 --kl-temp 2.0 \
  --load-4bit --seed 72
```

Research-only; no canonical registry, package or release artifact is touched.

## Gate

1. **Fence rate >= 15/20** and **not below the best prior fence (19/20)**.
2. **Exact next-command accuracy >= 9/20** and **strictly above the best prior
   exact (7/20)**. A tie is not a pass.
3. Train/validation SHA-256 values and row counts match this pre-registration;
   every terminal and setup assistant row has exactly one fenced bash command;
   no row contains the held-out benchmark marker.
4. The repository test suite (`pytest tests -q`, CPU) shows no new failures
   relative to the v38 record of 2739 passed.
5. On pass, write `docs/PASS_TERMINAL_TOOL_V39_TRAIN.md`; on fail, a rejection
   record with metrics and failing examples. No capability, release or ASI
   claim follows from this branch.
6. No Terminal-Bench rerun in this branch, regardless of the gate result.
