# Pre-registration: v36 terminal tool-use adapter (teacher recovery pairs)

v35 was rejected (`docs/REJECT_TERMINAL_TOOL_V35.md`): fence reached 20/28 but
exact next-command accuracy stopped at 10/28. v36 changes the data source
instead of repeating the same trajectory oversample. A local Qwen teacher
writes the recovery turn after a failed `python test_buggy.py`, and the gate
moves to a completely fresh validation split.

Terminal-Bench 4.1.0 remains held out. No Terminal-Bench task text, cache or
command is used anywhere in this branch. A Terminal-Bench rerun is not allowed
in this branch, regardless of the gate result.

## Frozen data

| item | value |
|---|---|
| train mix | `data/terminal_tool_v36/train_mix.jsonl`, 426 rows, SHA `2146d4a5cbc63ffc6748c48de8d060775f8ca984072d93753fbe3e1fc003c008` |
| validation | `data/terminal_tool_v36/validation.jsonl`, 28 rows, SHA `2d403e73ec3b2ad6cbb1459501717ac7d58193cf1a3dde23d427d1074cd216e1` |
| terminal train rows | 170 (10 code tasks + 9 shell tasks, cat/heredoc rows x3) |
| teacher recovery rows | 16, source `terminal_tool_teacher` |
| terminal validation rows | 28 (2 new code tasks + 4 new shell tasks) |
| replay | 20 each for the eight exact-skill domains (160 rows) |
| small functions | 80 rows |

Every training code trajectory contains, in order: `ls -la`, `cat buggy.py`,
`cat test_buggy.py`, the wrong command `python test_buggy.py`, a failing
`python -m pytest test_buggy.py -q`, a
`cat > buggy.py <<'PY' ... PY` heredoc edit, a passing
`python -m pytest test_buggy.py -q`, and the completion marker. Rows whose
command starts with `cat` (including the heredoc) are emitted three times
consecutively.

New training code tasks: `rotate_left` (buggy version does not wrap `k`) and
`roman_to_int` (buggy version ignores subtractive notation). Their
fixed/buggy/test sources are embedded in the builder and were verified
locally: buggy fails, fixed passes.

## Teacher recovery data

| item | value |
|---|---|
| model | `Qwen/Qwen2.5-1.5B-Instruct` (local HF cache) |
| quantization | 4-bit nf4, double quant, float16 compute |
| decoding | greedy, `max_new_tokens=96` |
| states | 16 fresh non-Terminal-Bench code-repair tasks |
| kept | 16 |
| rejected | 0 |
| recovery rows | `data/terminal_tool_v36/teacher_recovery.jsonl`, SHA `474b4cad7c585f4a92dcec5d7af702a79db7cb06da9be6587aeba4ccfcfb5abd` |
| raw log | `data/terminal_tool_v36/teacher_recovery_raw.json`, SHA `b644369426ff5ab740f428c0f8faa8f5aaf9b4e276e9c66b4410b5f6532bc708` |

Each state ends with the failed command `python test_buggy.py` and the output
`python: can't open file 'test_buggy.py': [Errno 2] No such file or
directory`. The task is to repair `buggy.py`; the tests are in
`test_buggy.py`. The teacher prompt uses the same one-command-per-turn SYSTEM
contract as training, states the allowed recovery set
(`cat test_buggy.py`, `python -m pytest test_buggy.py -q`, `ls -la`), and asks
for exactly one fenced bash block. Outputs were kept only when they parsed as
exactly one fenced command and matched an allowed command after whitespace
normalization. The 16 kept commands are 14
`python -m pytest test_buggy.py -q` and 2 `cat test_buggy.py`; the exact raw
outputs and prompts are in the raw log.

Teacher tasks (all new, non-Terminal-Bench): `clamp_value`, `signum`,
`digit_sum`, `parity_label`, `celsius_to_fahrenheit`,
`fahrenheit_to_celsius`, `rectangle_area`, `triangle_area`, `min_max`,
`reverse_words`, `snake_to_kebab`, `count_upper`, `strip_suffix`,
`percent_of`, `average`, `seconds_to_hms`.

## Fresh validation

New validation code tasks: `binary_gcd` and `caesar_shift`. New validation
shell tasks: `log-levels`, `py-files`, `env-home`, `last-lines`. None of
these names or prompts appear in the v33, v34 or v35 manifests, in those
validation files, or in the v36 training mix. Validation rows are
`terminal_tool` only. The builder refuses to emit the split if a name or full
validation prompt overlaps a prior validation set.

## Training

Init and KL reference are the rejected v35 adapter. Recipe: 300 steps, rank 32
/ alpha 64, lr 2e-5, KL beta 0.2, seq 512, seed 69, 4-bit base.

```bash
python -u research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data data/terminal_tool_v36/train_mix.jsonl \
  --out tmp/terminal_tool_adapter_v36 \
  --steps 300 --seq 512 --batch 1 --grad-accum 8 \
  --lr 2e-5 --warmup 20 --rank 32 --alpha 64 \
  --init-adapter tmp/terminal_tool_adapter_v35/adapter \
  --kl-ref tmp/terminal_tool_adapter_v35/adapter \
  --kl-beta 0.2 --kl-temp 2.0 \
  --load-4bit --seed 69
```

The base, rank, alpha and KL settings match the v35 recipe; only the data,
seed and starting adapter differ.

## Evaluation

Evaluate the v35 adapter (baseline) and the v36 candidate on the same frozen
28 states, greedily, with `research/eval_terminal_tool_v33.py`:

```bash
python research/eval_terminal_tool_v33.py \
  --adapter tmp/terminal_tool_adapter_v35/adapter \
  --data data/terminal_tool_v36/validation.jsonl \
  --out research/results/terminal_tool_v36_baseline.json
python research/eval_terminal_tool_v33.py \
  --adapter tmp/terminal_tool_adapter_v36/adapter \
  --data data/terminal_tool_v36/validation.jsonl \
  --out research/results/terminal_tool_v36_candidate.json
```

`N` is the number of validation rows (N = 28). The baseline is the v35
adapter measured on this new split, not the old v35-set numbers.

## Gate

1. Fence rate on the 28 fresh validation states: **>= 20/N** (fenced >= 20).
2. Exact next-command accuracy: **>= 12/N** (exact >= 12).
3. Both counts are **strictly better** than the v35 adapter measured on the
   same 28 states.
4. Manifest hashes and row counts match the frozen values above; every
   terminal and teacher assistant row has exactly one fenced bash command; no
   data row contains the held-out benchmark string; validation task names and
   prompts stay fresh.
5. On pass, write `docs/PASS_TERMINAL_TOOL_V36.md`; on fail, write a rejection
   record. The adapter stays research-only; no canonical registry, package or
   release change.
6. No Terminal-Bench rerun in this branch, regardless of the gate result.
