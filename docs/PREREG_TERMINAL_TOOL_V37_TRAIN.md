# Pre-registration: v37 full tool-call adapter (seeded 7B teacher)

Status: **frozen before training**. This supersedes the data-blocked training
section of `docs/PREREG_TERMINAL_TOOL_V37.md`: a later frozen collection
produced two passing full code trajectories under the same one-command
protocol, so training is authorized. The failed rows in the original collection
remain unchanged and are not used as SFT targets.

Terminal-Bench 4.1.0 remains held out. No Terminal-Bench task text, cache or
command is used anywhere in this branch. A Terminal-Bench rerun is not allowed
in this branch, regardless of the gate result.

## Teacher collection

| item | value |
|---|---|
| kernel | `gkhanava/atom-zero-v37-teacher-7b-inspect` |
| model | `Qwen/Qwen2.5-Coder-7B-Instruct` |
| quantization | 4-bit nf4 (double quant, float16 compute) |
| decoding | greedy (`do_sample=False`), max new tokens 192 |
| setup observations | `cat buggy.py`, `cat test_buggy.py` (30s timeout, shown before turn 1) |
| max turns | 8 |
| command timeout | 30 seconds |
| hidden check | `python -m pytest test_buggy.py -q` after every turn, never shown |

The kernel ran on a free Kaggle Tesla T4. The teacher saw both frozen task
files before its first turn, unlike the original 0/4 collection. Four
trajectories were kept; two passed pytest and emitted the completion marker.

| item | value |
|---|---|
| transcripts | `data/terminal_tool_v37/attempts/kaggle7b_inspect/transcripts.jsonl` |
| rows | 4 (2 passed, 2 failed) |
| SHA-256 | `75b1eab5c619ccfe3db79c6fc67bae97f8756857bfb765ea14584f3499446499` |
| manifest SHA-256 | `235d88e2ed8320ad22982864c2d5b74567dfcea7caa92741e94c5fc9ccfe3443` |
| task bundle SHA-256 | `01c9c950e738b4aeffdfa760f7dc983627ca5b28384e9ef636a034166254390c` |

Passing trajectories:

| task | turns used | final command | pytest |
|---|---:|---|---|
| `count_negatives` | 3 | `sed -i 's/value <= 0/value < 0/g' buggy.py`, pytest, marker | pass |
| `is_anagram` | 5 | failing `sed`, pytest, case-normalizing `sed`, pytest, marker | pass |

`swap_pairs` and `truncate_text` are still 0/8 turn-limit failures and are
excluded from the terminal SFT rows. No data is fabricated and no failed row is
deleted.

## Frozen training mix

Only the two passed trajectories contribute terminal rows. Every executed step
with a parsed command becomes one row: the user message is the exact prompt
shown to the teacher (including the seeded setup observations and previous
outputs) and the assistant target is the exact fenced command.

| item | value |
|---|---|
| train mix | `data/terminal_tool_v37/train_mix.jsonl` |
| rows | 248 |
| SHA-256 | `df52ac8faa1c432fa0071ab645e647d9709ca7807c16c5416a2d433548b8e5ae` |
| terminal rows | 8 (count_negatives 3, is_anagram 5) |
| replay | 20 each for the eight exact-skill domains (160 rows) |
| small functions | 80 rows |
| manifest | `data/terminal_tool_v37/train_mix_manifest.json` |
| terminal rows source | `terminal_tool` |

Replay sources are `time_tool`, `date_tool`, `gcd_tool`, `collatz_tool`,
`fibonacci_tool`, `factorial_tool`, `prime_tool`, `modpow_tool`, taken in order
from `data/tool_adapter_v28_eightdomain/train_mix.jsonl`. Small rows use the
25-function `SMALL_TOOLS` table from `research/tool_adapter_v26_dates.py`,
cycled to 80 rows, as in v36.

## Frozen validation rows

The four frozen task prompts in
`data/terminal_tool_v37/validation_tasks/validation.jsonl`
(SHA `3932d530e3fdc614da61f306205f07663b6d30b787f30ec863f93f9218814ff5`)
are expanded into a canonical next-command set. No new task text and no
Terminal-Bench data are used.

| task | kind | rows | expected commands |
|---|---|---:|---|
| `is_power_of_two` | code | 7 | `ls -la`, `cat buggy.py`, `cat test_buggy.py`, failing pytest, heredoc fixed source, passing pytest, marker |
| `longest_common_prefix` | code | 7 | same shape with its frozen fixed source |
| `git-branch` | shell | 3 | `ls -la`, `git branch --show-current`, marker |
| `sort-by-size` | shell | 3 | `ls -la`, `ls -lS \| awk 'NR>1{print $NF}' \| head -3`, marker |

| item | value |
|---|---|
| validation | `data/terminal_tool_v37/validation.jsonl` |
| rows | 20 |
| SHA-256 | `ea032526009f26f2d0f73dadfe815a72cc5874ae13e6b6ca91ac6540005a5ca0` |
| source seed rows | 4, frozen above |
| construction | 2 code trajectories x 7 steps + 2 shell trajectories x 3 steps |

The shell probes and code pytest tails come from the frozen
`data/terminal_tool_v37/verification.json`. The user prompts use the same SYSTEM
template as the teacher transcripts, including the Kaggle runner path; this gate
does not execute commands, so no machine path is invoked.

This is a next-command format gate, not the full 8-turn rollout described in
`validation_tasks/PLAN.md`. Full-task rollout success is not measured here and
is not claimed.

## Training recipe

Init and KL reference are the rejected v36 adapter, copied from
`tmp/terminal_tool_adapter_v36/adapter` (rank 32 / alpha 64, base
`byjameson/atom-zero-1.5b`). Recipe: 300 steps, rank 32 / alpha 64, lr 2e-5,
warmup 20, KL beta 0.2, seq 512, batch 1, grad accumulation 8, seed 70, 4-bit
base on the local RTX 3050.

```bash
python -u research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data data/terminal_tool_v37/train_mix.jsonl \
  --out tmp/terminal_tool_adapter_v37 \
  --steps 300 --seq 512 --batch 1 --grad-accum 8 \
  --lr 2e-5 --warmup 20 --rank 32 --alpha 64 \
  --init-adapter tmp/terminal_tool_adapter_v36/adapter \
  --kl-ref tmp/terminal_tool_adapter_v36/adapter \
  --kl-beta 0.2 --kl-temp 2.0 \
  --load-4bit --seed 70
```

The adapter is research-only. No canonical registry, package or release
artifact is touched.

## Evaluation

Evaluate the v36 adapter (baseline) and the v37 candidate on the same frozen 20
rows, greedily, with `research/eval_terminal_tool_v33.py`:

```bash
python research/eval_terminal_tool_v33.py \
  --adapter tmp/terminal_tool_adapter_v36/adapter \
  --data data/terminal_tool_v37/validation.jsonl \
  --out research/results/terminal_tool_v37_baseline.json
python research/eval_terminal_tool_v33.py \
  --adapter tmp/terminal_tool_adapter_v37/adapter \
  --data data/terminal_tool_v37/validation.jsonl \
  --out research/results/terminal_tool_v37_candidate.json
```

## Gate

The v36 gate rates are 20/28 fenced and 12/28 exact. Scaling both rates to the
20 frozen rows and rounding up gives:

1. **Fence rate >= 15/20** on the frozen validation rows.
2. **Exact next-command accuracy >= 9/20**.
3. Both counts are **strictly better** than the v36 adapter measured on the
   same 20 rows. A tie is not a pass.
4. The train and validation SHA-256 values and row counts match this
   pre-registration; every terminal assistant row has exactly one fenced bash
   command; no row contains the held-out benchmark marker; the frozen seed-row
   hash matches `3932d530...`.
5. The repository test suite (`pytest tests -q`, CPU) shows no new failures
   relative to the v36 record of 2735 passed.
6. On pass, write `docs/PASS_TERMINAL_TOOL_V37_TRAIN.md`; on fail, write a
   rejection record with metrics and failing examples. No capability, release
   or ASI claim follows from this branch.
7. No Terminal-Bench rerun in this branch, regardless of the gate result.
