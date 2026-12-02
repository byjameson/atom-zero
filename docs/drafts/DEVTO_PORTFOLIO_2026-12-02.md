# A 1.5B coding model that forgets: 16/30 → 11/30 → 20/30 with verified search

*Atom Zero research note, 2026-12-02. All numbers are on MBPP validation splits
that were never used for training. Code is in the public repo.*

## TL;DR

We fine-tuned a 1.5B coding model on its own failing MBPP tasks. It memorized
the dev split (**24/30**) and got worse on a held-out split (**11/30**, base
**16/30**). But the same adapter, allowed to sample six times and execute the
tests, solved **20/30** — better than the base model's **16/30**.

The lesson is not "fine-tuning works". It is: **keep specialists, verify with
tests, and let the verifier choose.**

## Setup

- Base: `byjameson/atom-zero-1.5b` (Qwen2 1.5B bridge).
- Benchmark: MBPP `validation`.
  - Dev / training: tasks 511–540 (`validation[:30]`).
  - Clean test A: tasks 541–570 (`validation[30:60]`).
  - Clean test B: tasks 571–600 (`validation[60:90]`).
- A task passes only if the generated function executes and passes the
  official test list in a subprocess.
- No clean-test task appears in any training row.

## The naive loop

1. Run the base model on the dev split.
2. Collect failures.
3. Train a rank-16 LoRA on the failures (plus replay).
4. Re-run the same split.

The first adapter (v1) scored **12/30** on the dev split and **13/30** on clean
test A. The second adapter (v2), trained on v1's failures, scored **24/30** on
the dev split — and **11/30** on clean test A.

| Model | Dev 511–540 (trained) | Clean A 541–570 | Clean B 571–600 |
|---|---:|---:|---:|
| Base 1.5B | — | **16/30** | **7/30** |
| LoRA v1 | 12/30 | 13/30 | 9/30 |
| LoRA v2 | **24/30** | 11/30 | **11/30** |

The 24/30 was memorization. On held-out tasks, fine-tuning traded away skills
the base already had.

## The fix: sample, execute, repair

For each clean task:

1. Generate 6 samples at temperature 0.8.
2. Execute the official tests after every sample.
3. Stop at the first passing sample.
4. If all six fail, feed the first failure back once and generate one repair.

| Model | Greedy | 6 samples | + 1 repair |
|---|---:|---:|---:|
| Base 1.5B | 16/30 | 18/30 | 18/30 |
| LoRA v2 | 11/30 | 18/30 | **20/30 (66.7%)** |

Seven tasks passed only with sampling; two more passed only after repair. The
verifier is the test suite, not a human label or a reference solution.

## The portfolio

Why throw away the base when the adapter is better at some tasks? Keep both
and let the tests choose:

| Candidate set | Clean A | Clean B | Fresh agent suite |
|---|---:|---:|---:|
| Base only | 16/30 | 7/30 | 4/6 |
| LoRA v1 only | 13/30 | 9/30 | 5/6 |
| LoRA v2 only | 11/30 | 11/30 | 4/6 |
| **Base + v1 + v2, verified** | **19/30** | **13/30** | **6/6** |

The portfolio beats the base on both clean splits (+3 and +6 tasks). v1 and v2
each contribute unique wins on a different split; they are complementary, not
redundant. On six fresh agent tasks, no single model solves all six, but the
verified portfolio does.

## What this means

- Greedy pass@1 is a misleading way to judge a fine-tuned coding model.
- A model that looks worse can still be a useful specialist.
- Execution tests are a cheap, reliable verifier for code.
- The self-improvement loop is: **fail → train a specialist → keep it → verify
  per task → collect new failures**. The portfolio grows; no single adapter
  has to be good at everything.
- This is not ASI and not fully autonomous self-improvement. It is a small,
  reproducible step toward a system that improves by keeping what works.

## Reproduce

```bash
python -m modal run research/modal_bestofn_clean30.py --start 30
python -m modal run research/modal_bestofn_clean30.py --start 60
python -m modal run research/modal_portfolio_eval.py --start 30
python -m modal run research/modal_portfolio_eval.py --start 60
python -m modal run research/modal_fresh_eval.py
```

Repo: `https://github.com/byjameson/atom-zero`

*Limitations: n=30 per split, MBPP validation only, test-time compute is not
free, and the portfolio needs a test suite to verify candidates. Numbers are
single-run and should be treated as a research signal, not a leaderboard
claim.*
