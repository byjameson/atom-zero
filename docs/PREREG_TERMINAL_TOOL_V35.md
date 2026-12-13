# Pre-registration: v35 terminal tool-use adapter (oversampled cat/heredoc)

v34 was rejected (`docs/REJECT_TERMINAL_TOOL_V34.md`). v35 targets the observed
failure mode directly: `cat`-based inspection and heredoc edits are repeated
three times in training, and every code trajectory shows the wrong
`python test_buggy.py` command followed by a pytest recovery turn.

Terminal-Bench 4.1.0 remains held out. No Terminal-Bench task text, cache or
command is used anywhere in this branch.

## Frozen data

| item | value |
|---|---|
| train mix | `data/terminal_tool_v35/train_mix.jsonl`, 382 rows, SHA `276728ffc102b943ccd6df99e60c87dafcbcaaeb121f27a978018f7d6e33d4aa` |
| validation | `data/terminal_tool_v35/validation.jsonl`, 28 rows, SHA `fb24a6d180a839c662601b8ba126a5d080e887cab62997e670584818bdecec7e` |
| terminal train rows | 142 (8 code tasks + 9 shell tasks, cat/heredoc rows x3) |
| terminal validation rows | 28 (2 new code tasks + 4 new shell tasks) |
| replay | 20 each for the eight exact-skill domains (160 rows) |
| small functions | 80 rows |

Every training code trajectory contains, in order: `ls -la`, `cat buggy.py`,
`cat test_buggy.py`, the wrong command `python test_buggy.py`, a failing
`python -m pytest test_buggy.py -q`, a
`cat > buggy.py <<'PY' ... PY` heredoc edit, a passing
`python -m pytest test_buggy.py -q`, and the completion marker. Rows whose
command starts with `cat` (including the heredoc) are emitted three times
consecutively so the inspection/edit pattern dominates the terminal rows.

New training code tasks: `dedupe_preserve` (buggy set conversion loses order),
`title_case` (buggy uppercases), `safe_divide` (buggy divides without a zero
guard; fixed returns None). They are embedded in the builder together with
their fixed/buggy sources and tests, and were verified locally: buggy fails,
fixed passes.

New validation code tasks: `matrix_transpose` and `word_freq`. New validation
shell tasks: `sha256-check`, `head-access`, `bytes-data`, `grep-failed`. None of
these names or prompts appear in the v33 or v34 manifests; validation rows are
`terminal_tool` only.

## Training

Init and KL reference are the rejected v34 adapter. Recipe: 300 steps, rank 32
/ alpha 64, lr 2e-5, KL beta 0.2, seq 512, seed 68, 4-bit base.

```bash
python -u research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data data/terminal_tool_v35/train_mix.jsonl \
  --out tmp/terminal_tool_adapter_v35 \
  --steps 300 --seq 512 --batch 1 --grad-accum 8 \
  --lr 2e-5 --warmup 20 --rank 32 --alpha 64 \
  --init-adapter tmp/terminal_tool_adapter_v34/adapter \
  --kl-ref tmp/terminal_tool_adapter_v34/adapter \
  --kl-beta 0.2 --kl-temp 2.0 \
  --load-4bit --seed 68
```

The base, rank, alpha and KL settings match the v34 recipe; only the data,
seed and starting adapter differ.

## Evaluation

Evaluate the v34 adapter (baseline) and the v35 candidate on the same frozen 28
states, greedily, with `research/eval_terminal_tool_v33.py`:

```bash
python research/eval_terminal_tool_v33.py \
  --adapter tmp/terminal_tool_adapter_v34/adapter \
  --data data/terminal_tool_v35/validation.jsonl \
  --out research/results/terminal_tool_v35_baseline.json
python research/eval_terminal_tool_v33.py \
  --adapter tmp/terminal_tool_adapter_v35/adapter \
  --data data/terminal_tool_v35/validation.jsonl \
  --out research/results/terminal_tool_v35_candidate.json
```

`N` is the number of validation rows (N = 28).

## Gate

1. Fence rate on the 28 fresh validation states: **>= 20/N** (fenced >= 20).
2. Exact next-command accuracy: **>= 12/N** (exact >= 12).
3. Both counts are **strictly better** than the v34 adapter measured on the
   same 28 states (baseline is not the old v34-set number).
4. Manifest hashes and row counts match the frozen values above; every terminal
   assistant row has exactly one fenced bash command; no data row contains the
   held-out benchmark string; validation task names stay fresh.
5. On pass, write `docs/PASS_TERMINAL_TOOL_V35.md`; on fail, write a rejection
   record. The adapter stays research-only; no canonical registry, package or
   release change.
6. No Terminal-Bench rerun in this branch, regardless of the gate result.
