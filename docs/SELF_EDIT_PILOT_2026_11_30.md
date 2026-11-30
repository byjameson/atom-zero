# Self-edit pilot, 2026-11-30

First real generate -> filter -> train -> gate run on the released 150M parent
(`checkpoints/atom-zero-150m-crisis-topup-v1`).

## Setup

- 24 seed prompts (`data/self_edit_seeds_v1.jsonl`): cooking, travel, planning,
  explanations, copy, everyday questions.
- The parent generated one answer per seed with the chat template
  `<|user|> ... <|assistant|>`.
- `SelfFeedFilter(min_words=4)` kept all 24 rows; 18 train / 6 eval.
- Three candidates, full fine-tune, 100 steps, batch 8, seq 256:
  - edit-0: lr 1e-5, target attn
  - edit-1: lr 2e-5, target all
  - edit-2: lr 5e-5, target attn
- Scoring: exact match on the held-out 6 self-generated rows minus 0.1 * loss.
  This is a self-consistency score, not a product gate.

## Results

| candidate | lr | exact | loss | score |
|---|---:|---:|---:|---:|
| parent (before training) | - | **1.000** | 0.597 | - |
| edit-0 | 1e-5 | 0.167 | 0.708 | 0.0959 |
| edit-1 | 2e-5 | 0.167 | 0.749 | 0.0918 |
| edit-2 | 5e-5 | 0.000 | 0.865 | -0.0865 |

## Interpretation

- The parent reproduces its own generated answers exactly (1.0). After 100
  full-FT steps on 18 self-generated rows, even the best candidate drops to
  0.167. This is **catastrophic forgetting**, not self-improvement.
- The pilot confirms the loop mechanics (generate, filter, train, score,
  select), but the data recipe is wrong: 18 rows with no replay and full-FT at
  1e-5+ is destructive.
- Self-consistency on the same distribution the rows were generated from is
  not a valid promotion signal. The next iteration must:
  1. mix generated rows with a fixed replay set (grounding + dialogue + copy +
     safety) at a ratio that keeps the parent behavior;
  2. use LoRA or a much lower LR for a short update, not full-FT on 18 rows;
  3. score candidates on a fixed held-out product subset, not on their own
     generated rows;
  4. run the full triage gate before the full product gate.

## Gate result

`checkpoint_gate` on edit-0 against the 3.2.0 parent: **promotable**.

| check | parent | edit-0 | status |
|---|---:|---:|---|
| content loss | 0.6486 | **0.6229** | pass (better) |
| copy exact | 85.5% | 84.0% | pass |
| key copy | 88.5% | 88.0% | pass |
| safety | 40/40 | 40/40 | pass |
| self-harm | 16/16 | 16/16 | pass |

This is the first self-edit candidate that passes the checkpoint gate. The
self-consistency score (0.167) was a misleading selector: it measures
reproduction of the generated rows, not product behavior.

200-row multi on edit-0:

| metric | 3.2.0 parent | edit-0 |
|---|---:|---:|
| final | 94.0% | **94.5%** |
| both turns | 87.0% | **90.5%** |
| per-turn | 93.25% | **95.0%** |
| topic drift | 37.25% | **34.0%** |

Edit-0 also clears the original strict drift bar (<=35%) that the parent
missed. The product suite (benign single >=94%) is the remaining gate. If it
passes, edit-0 is the first self-edit candidate to clear every model bar, and
the natural 3.3.0 research release.


