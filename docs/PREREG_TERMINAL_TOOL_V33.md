# Pre-registration: v33 terminal tool-use format adapter

Frozen before training. Terminal-Bench 4.1.0 remains held out and is **not**
used for training or selection. This branch targets the command-format failure
seen in the smoke baseline, not a new exact-skill domain.

## Data

| item | value |
|---|---|
| train mix | `data/terminal_tool_v33/train_mix.jsonl`, 384 rows, SHA `7bea3482...` |
| validation | `data/terminal_tool_v33/validation.jsonl`, 18 rows, SHA `8e97c7a3...` |
| terminal train steps | 44 (5 code-repair tasks + 5 shell tasks, one command per turn) |
| terminal validation steps | 18 (2 held-out code-repair tasks + 2 held-out shell tasks) |
| replay | 30 each for the eight exact-skill domains |
| small functions | 100 |

The code-repair tasks are mutations of local `data/agent_skills` tasks; the
shell tasks are new synthetic tasks. None come from Terminal-Bench. Every
assistant turn is exactly one fenced bash command, including the final
`echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` marker.

## Training recipe

Base `byjameson/atom-zero-1.5b`, init and KL ref
`tmp/eightdomain_adapter_v28/adapter`; 300 steps, rank 32 / alpha 64,
lr 3e-5, KL beta 0.2, seq 512, seed 66, 4-bit.

## Frozen checks (all required)

1. **Fence rate** on the 18 validation states: at least **16/18** responses
   contain exactly one fenced bash block.
2. **Next-command accuracy**: normalized parsed command equals the oracle next
   command on at least **10/18** states.
3. Baseline comparison: the eight-domain adapter is evaluated first; the v33
   adapter must improve both metrics.
4. Marker discipline: no training row contains prose outside the fenced block;
   no validation prompt or command is copied from Terminal-Bench.
5. On pass, record the adapter, metrics and failure examples in
   `docs/PASS_TERMINAL_TOOL_V33.md`; on fail, record a rejection and keep the
   adapter out of the canonical registry.

No release, no Terminal-Bench rerun in this branch, no general agent or
ASI/RSI claim.
