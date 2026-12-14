# Pre-registration: v48 3B research continuation

Status: **frozen before v48 training**. The 1.5B cloning loop is exhausted
(v47 = v44 = 1/12 on v46). The 3B teacher is the stronger policy; this branch
continues its training on the frozen v47 mix and measures it on the same fresh
v46 holdout.

## Candidate

| item | value |
|---|---|
| base | `Qwen/Qwen2.5-Coder-3B-Instruct`, 4-bit nf4 |
| init | v41 3B adapter, SHA `4af5a6a953c0ab8691311de5714458969c02bb6c4338f3b119ec6cdc10e70319` |
| KL reference | none (continued fine-tune, lower lr) |
| data | `data/terminal_tool_v47/train_mix.jsonl`, SHA `4cf07a28b6b3acd378ae5bf70bcf6abe307074ac83eb081a2d3f68944a9e59a7` |
| steps | 300, batch 4 x grad-accum 2, lr 1e-5, warmup 20, seq 512, seed 77, 4-bit, free Colab T4 |
| archive | private `v48_3b/` |

No v46 data is used for training.

## Evaluation

- v41 baseline is being measured on v46 with the same protocol (no seed
  inspection, 8 turns, 30 s, heredoc hint, greedy, hidden pytest).
- v48 is evaluated once on v46 after training.
- Success = marker + green pytest.

## Decision bands

The v41 baseline is now measured on v46: **7/12** (`deep_merge`, `lis_length`,
`majority_element`, `nth_prime`, `pack_bins`, `pair_sums`, `rain_water`;
4 tests_failed + 1 parse_error; SHA `d063e7b0...`). The bands are therefore
applied as:

- **>= 8/12:** v48 improves over the v41 baseline; continue the 3B branch.
- **7/12:** parity; keep v41, do not ship v48.
- **<= 6/12:** regression; discard v48.

No Terminal-Bench run, release, safety or ASI/RSI claim. TB 4.1.0 stays 0/3 and
held out.
