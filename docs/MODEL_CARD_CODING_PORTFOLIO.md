# Atom Zero 1.5B coding portfolio — model card (release candidate)

Status: **release candidate, not published** (2026-12-02).
Base: `byjameson/atom-zero-1.5b` (Apache-2.0). Adapters: research artifacts,
not publicly released.

## Overview

This is a **system-level coding controller**, not a new base model. Six
candidates share one 1.5B base; a test runner verifies each proposed patch and
returns the first one that passes. The verifier is the task's own test suite.

| Candidate | Role |
|---|---|
| base | general base |
| lora_v1 | MBPP specialist |
| lora_v2 | hard-example specialist |
| distill_v3 | teacher-distilled specialist |
| distill_v4_pilot | 100-task self-distilled specialist |
| distill_v4_full | 374-task self-distilled specialist |

## Intended use

- Fixing a Python file when a test command is available.
- Local or sandboxed coding agents that can execute tests.
- Research on execution-verified portfolios and skill retention.

Not intended for: open-ended chat, fact questions, code generation without
tests, safety-critical code, or claims of autonomous self-improvement.

## Training data

- v1/v2: MBPP train-derived SFT (task-specific; v2 targets hard examples).
- v3: Qwen2.5-Coder-7B teacher traces on verified failures (144 rows).
- v4-pilot: 100 MBPP train tasks, 73 verified solutions, 673 rows.
- v4-full: 374 MBPP train tasks, **279 verified solutions**, **1,816 rows**
  (base solutions preferred; specialists fill gaps).
- MBPP validation 541–600 was never trained on, but was used to gate
  v1/v3/v4. Treat specialist numbers as selection-aware.

## Evaluation

### Agent gate (12 tasks, new)

| Split | Tasks | Portfolio pass@1 | Portfolio pass@k |
|---|---:|---:|---:|
| Train | 3 | 3/3 | 3/3 |
| Holdout | 3 | 3/3 | 3/3 |
| Fresh | 6 | 6/6 | 6/6 |

Artifact: `research/results/portfolio_agent_gate.json`.

VM package tests: **1996 passed** and the self-improvement benchmark **20/20**
(Ubuntu CPU).

### MBPP external split (541–570, two attempts + test feedback)

| Candidate | pass@1 | pass@2 |
|---|---:|---:|
| base | 16/30 | 17/30 |
| v1 | 13/30 | 14/30 |
| v2 | 11/30 | 12/30 |
| v3 | 10/30 | 13/30 |
| v4-pilot | 14/30 | 17/30 |
| v4-full | 13/30 | 18/30 |
| **Portfolio** | — | **22/30** |
| Qwen2.5-1.5B | 18/30 | 18/30 |

McNemar exact p≈0.22 (5 portfolio-only vs 1 Qwen-only): directional, not
significant on 30 tasks.

### Second split (571–600)

6-model portfolio: **16/30 greedy**, **18/30** with v4-full repair;
Qwen2.5-1.5B: 16/30. Combined 6-model harness: **37/60 vs 34/60** with repair.

## Run

```bash
python research/portfolio_runner.py \
  --source-dir examples/agent_loop_fresh/run_length_encode \
  --target-file buggy.py \
  --test-command "python -m pytest test_buggy.py -q" \
  --adapter base= \
  --adapter lora_v1=/path/to/adapter
```

The config is `configs/coding_portfolio.json`.

End-to-end runner smoke (fresh `run_length_encode`): base **0/0**, LoRA v1
**1/1**, winner **lora_v1**. Artifact:
`research/results/portfolio_runner_smoke.json`.

## Limits

- **~6× inference compute** versus one model; the verifier selects.
- Not a single model and not a raw pass@1 win over Qwen2.5-1.5B.
- MBPP-trained; general coding and non-Python tasks are out of scope.
- Adapters are internal; no public release without approval.
- No AGI or autonomous self-improvement claim.

## Artifacts

- `configs/coding_portfolio.json`
- `docs/CODING_PORTFOLIO.md`
- `research/portfolio_runner.py`
- `research/results/portfolio_agent_gate.json`
- `research/results/external_portfolio.json`
- `research/results/portfolio_eval_6m_merged.json`
