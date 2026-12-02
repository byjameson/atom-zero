# Continual-learning demo plan (2026-12-02)

This note records the external trend check and turns it into one concrete,
gated demo. It is a plan, not a result.

## What the review said

I asked ChatGPT (Turkish): "Şu an AI'da en popüler şey ne? Projeyi nereye
doğru çekelim ki sükse yapsın?" The useful part of the answer:

- The strongest fit is **self-evolving AI agents / continual learning**, not
  another chat-quality race.
- Position Atom Zero as a **local self-evolving AI**: it gains new skills and
  keeps old ones.
- The marketable demo is a **live learning demo**: teach a new skill, turn the
  teacher off, test on unseen tasks, and report retention of old skills.
- Do not chase parameter count; spend the GPU budget on the learning
  algorithm.

Two citations in the answer check out:

- Hugging Face, *State of Open Source: Fall 2026* (2026-11-30): agent-tagged
  clients created about **1 in 7 new Hub repositories** in September 2026;
  agents/MCP were about **20% of classifiable new Spaces** (up from 3% in
  2024). This is a platform-activity statistic, not a model-capability claim.
- *Are Self-Evolving Agents Continual Learners?* (arXiv 2610.25858,
  2026-10-19): self-evolving agents improve plasticity but lose stability;
  shared prompt/workspace edits cause interference and overwriting, and
  similarity retrieval still suffers from foreign-memory collision. This is
  exactly the pattern we saw with v1/v2/v3/v4.

## What we adopt

- **Positioning:** "Atom Zero — an open-source local AI that learns new skills
  instead of staying frozen." The near-term technical theme is **Autonomous
  Continual Learning**, not ASI.
- **Demo shape:** skill acquisition + retention, with the teacher/RAG off at
  test time. Tests are allowed as the verifier; fetching the exact solution is
  not.
- **Model:** 1.5B coding controller for the coding demo. The 300M routed tier
  stays the chat/copy tier; it is not the skill-acquisition demo.
- **Stability mechanism:** keep the execution-verified portfolio. Our v1-v4
  results show that a narrow adapter can add unique wins while losing
  general accuracy; the portfolio keeps the base and selects the specialist
  per task.

## What we reject or qualify

- ChatGPT's 15% -> 40% -> 65% -> 85% learning curve is an **illustrative
  target**, not a measured result. We will publish measured numbers only.
- The Hugging Face "1 in 7 repos" statistic is about agent-created
  repositories; it does not prove that agents learn continually.
- "Teacher off" must also mean "no retrieval of the exact solution". A test
  suite is still allowed as the verifier.
- No claim of online weight updates during a chat. The loop is between
  training/evaluation sessions, not gradient descent inside a conversation.

## One concrete demo

**Skill:** interval merging (or Roman numerals) with a disjoint split.

1. **Baseline:** base 1.5B, greedy + one feedback repair, on 20 held-out
   tasks of the skill. Record pass@1.
2. **Learn:** on a disjoint train split, generate best-of-6 + repair
   candidates with base/v1/v2; keep only test-passing solutions; train a
   rank-8 adapter (400 steps, replay-heavy).
3. **Test:** teacher and solution-retrieval off. Same prompt and tests on the
   20 held-out tasks.
4. **Retention:** run the clean 30-task MBPP splits and the fresh six-task
   agent suite before and after. A specialist is kept only if it adds unique
   wins and does not drop retention by more than one task.
5. **Report:** before/after table, per-task outcomes, adapter SHA-256, and
   whether the new adapter enters the verified portfolio.

**Success bar:** new skill improves by at least 10 percentage points, retention
drops by at most one task, and the portfolio adds at least one unique win.
Otherwise record the negative result and change the data recipe.

## Implemented demo probe

`research/modal_rle_demo.py` is the first concrete probe:

- 20 held-out run-length-encoding cases; one buggy seed function.
- Base 1.5B vs v1/v2/v3/v4-pilot, three samples each, tests executed.
- The portfolio passes a case if any candidate passes it; the verifier picks.
- Retention is reported from the already-measured clean-30 and fresh-six
  suites; this probe does not retrain.
- Output: `atom-zero-skills/rle_demo.json`.

**Measured 2026-12-02 (greedy + one repair, 20 held-out cases):**

| Model | First attempt | Best of 2 |
|---|---:|---:|
| Base 1.5B | 1/20 | 5/20 |
| LoRA v1 | 0/20 | 5/20 |
| LoRA v2 | 0/20 | **20/20** |
| Distill v3 | **20/20** | **20/20** |
| Distill v4 pilot | 1/20 | 1/20 |
| **Portfolio (verifier)** | — | **20/20** |

Retention from the already-measured suites: base **16/30** clean and **4/6**
fresh; portfolio **19/30** clean and **6/6** fresh.

Interpretation: specialists are not interchangeable — v2 and v3 acquire RLE,
v1 and v4 do not. The portfolio wins because the verifier selects per case.
This is a **skill-transfer/system-level continual-learning** demo, not a new
weight update and not autonomous self-improvement.

This is a **skill-transfer** demo, not a new gradient update. The full v4 run
is the weight-update counterpart.

## Current evidence and constraints

- 5-model portfolio (base + v1 + v2 + v3 + v4-pilot), split B: **16/30
  greedy**, **17/30** with v4's repair; fresh **6/6**.
- Full 374-task v4 is running on Modal A100; gate pending.
- OVH AI Training GPU quota is blocked by HTTP 402; support ticket
  **CS17285984** is open. The $200 FREETRIAL credit and VISA payment method
  are active; CPU jobs work.
- Until GPU quota is granted, use Modal A100/A10G for the demo; move the
  full run to OVH when the ticket is answered.
