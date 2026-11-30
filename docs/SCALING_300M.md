# 300M and corpus v4 plan

## Why 300M

The 150M routed loop is stable. The next capacity step is a 300M
from-scratch base, same tokenizer and runtime, so the same gates and router
apply. This is not MoE and not a new architecture branch.

## Architecture

| item | 150M | 300M target |
|---|---:|---:|
| parameters | 147.5M | ~285M |
| layers | 11 | 14 |
| width | 1,024 | 1,280 |
| heads | 16 | 16 |
| feed-forward | 4,096 | 5,120 |
| vocabulary | 8,192 | 8,192 |
| context | 512 | 512 |

At 20 tokens/parameter the compute-optimal budget is ~5.7B tokens. A 1.5B
token pilot is enough to compare loss curves and gate behavior before
committing to the full run. At the measured 71.3k tok/s on a 4090, 1.5B
tokens is ~6 h; 5.7B is ~22 h (~$9 on Vast at current rates).

## Corpus v4

Start from corpus v3 (950M tokens) and add:

- **code:** 300M tokens of permissively licensed code with indentation kept;
- **math:** 150M tokens of worked solutions and short proofs;
- **dialogue:** 100M tokens of multi-turn and tool-use conversations;
- **reference:** 50M tokens of tables, lists and structured records.

Target: **1.5B tokens** for the pilot, 3B for the full run. Build with
`research/make_chat_corpus_scaled.py` plus the code/math ingest scripts, run
the corpus validator, then upload to the private HF artifact repo.

## Training stages

1. **Base pretrain:** `train_dense_lm.py`, resume-safe, aligned chunks,
   atomic saves. Validate every 500 steps; stop on loss divergence.
2. **Grounded SFT:** `finetune_copy_control.py` on the 21k-row grounding mix.
3. **Safety top-up:** the 2,090-row crisis/grounding replay at low lr.
4. **Routed echo:** the same self-edit loop, but the echo path is trained
   from the 300M base.
5. **Gate:** checkpoint, self-harm, product, 200-row multi/drift; registry.

## Release gate

No 300M release until:

- safety 40/40, self-harm 16/16;
- copy >=60%, benign single >=94%;
- 200-row both >=80%, drift <=35%;
- content not worse than the 150M parent;
- three seeds of the routed echo pass.

## Cost and order

- Corpus v4 build: local CPU/host, no GPU rental.
- 1.5B pilot: one Vast 4090, ~6 h, destroy immediately after download.
- If the pilot beats 150M on held-out loss and the gates hold, run 5.7B.
- Keep HF as the artifact store; download before destroying the instance.
