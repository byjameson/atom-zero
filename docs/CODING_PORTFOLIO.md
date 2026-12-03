# Atom Zero 1.5B coding portfolio — release candidate

Status 2026-12-02: **release candidate, not published.** The adapters are
research artifacts; no public model repo or PyPI release yet. This is a
system-level package, not a new base model.

## What it is

Six candidates share the public `byjameson/atom-zero-1.5b` base:

| Label | Role | Adapter |
|---|---|---|
| `base` | general base | — |
| `lora_v1` | MBPP specialist | `/models/atom-zero-mbpp-lora-15b` |
| `lora_v2` | hard-example specialist | `/models/atom-zero-mbpp-lora-15b-v2` |
| `distill_v3` | teacher-distilled specialist | `/models/atom-zero-distill-v3` |
| `distill_v4_pilot` | 100-task self-distilled | `/models/atom-zero-selfdistill-v4` |
| `distill_v4_full` | 374-task self-distilled | `/models/atom-zero-selfdistill-v4-374` |

The runner generates a patch with each candidate, runs the task tests in a
sandbox, and returns the first passing patch. The verifier is the tests, not a
learned router. Compute is about 6× a single model.

## Measured results

### Agent gate (new, 2026-12-02)

| Split | Tasks | Portfolio pass@1 | Portfolio pass@k |
|---|---:|---:|---:|
| Train | 3 | **3/3** | **3/3** |
| Holdout | 3 | **3/3** | **3/3** |
| Fresh | 6 | **6/6** | **6/6** |

Artifact: `research/results/portfolio_agent_gate.json`.

### Local reproduction (2026-12-04)

The host RTX 3050 smoke now reproduces the `run_length_encode` result with
**generation prompts**:

| candidate | pass@1 | pass@2 |
|---|---:|---:|
| base | 0/0 | 0/0 |
| lora_v1 | **1/1** | **1/1** |

Artifact: `research/results/controller_rle_smoke_local.json`.

The full fresh-six local gate with the same prompt mode:

| candidate set | fresh pass@1 / pass@2 |
|---|---:|
| base | **3/6** |
| 6-model portfolio | **6/6** |

Winners: base on `dedupe_preserve`, `matrix_transpose`, `safe_divide`; v1 on
`run_length_encode`, `roman_to_int`, `balanced_brackets`. Artifact:
`research/results/portfolio_agent_gate_local.json`.

Key finding: the adapters were trained on "write a Python function for this
task" prompts. The old repair prompt ("fix this file") made both base and v1
fail; `portfolio_runner` now defaults to `--prompt-mode generate`, and repair
mode includes the test file and the failure trace. This portfolio is a
research artifact, not part of the 4.2.0 product release.

### True pass@k (2026-12-04)

`research/agent_pass_at_k.py` draws independent samples; it does not count
feedback retries as pass@k. On `run_length_encode` with the v1 adapter, four
samples at temperature 0.7:

| metric | value |
|---|---:|
| passing samples | **1/4** |
| pass@1 | **0.25** |
| pass@2 | **0.50** |
| pass@4 | **1.00** |

Artifact: `research/results/pass_at_k_rle.json`. The portfolio gate still
reaches 6/6 because it tries multiple candidates and two feedback attempts;
that is a different quantity from single-sample pass@k.

Across the six fresh tasks with v1, four independent samples each:

| task | passing samples |
|---|---:|
| balanced_brackets | 3/4 |
| dedupe_preserve | 1/4 |
| matrix_transpose | 4/4 |
| roman_to_int | 3/4 |
| run_length_encode | 1/4 |
| safe_divide | 4/4 |
| **aggregate** | **pass@1 0.667, pass@2 0.833, pass@4 1.000** |

Artifact: `research/results/pass_at_k_fresh_v1.json`.

The structured tool controller and its human-gated packet path are documented
in [`STRUCTURED_CONTROLLER.md`](STRUCTURED_CONTROLLER.md): fresh six **6/6**,
MBPP 11–40 **11/30**, with a separate negative result for zero-shot tool
selection.

### MBPP external split (541–570)

Two attempts per candidate, test feedback, greedy:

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

McNemar exact p≈0.22 (5 portfolio-only tasks vs 1 Qwen-only). Directional, not
significant on 30 tasks.

### Second split (571–600)

The 6-model portfolio is 16/30 greedy and **18/30** with v4-full's repair;
Qwen2.5-1.5B is 16/30. Combined 6-model harness: **37/60 vs 34/60** with
repair.

## Run it

```bash
python research/portfolio_runner.py \
  --source-dir examples/agent_loop_fresh/roman_to_int \
  --target-file buggy.py \
  --test-command "python -m pytest test_buggy.py -q" \
  --adapter base= \
  --adapter lora_v1=/path/to/adapter
```

The adapter paths above are Modal volume paths. Download them locally, or run
with `/models` mounted. The config is `configs/coding_portfolio.json`.

End-to-end runner smoke (fresh `run_length_encode`): base **0/0**, LoRA v1
**1/1**, winner **lora_v1**; artifact
`research/results/portfolio_runner_smoke.json`.

## Limits

- Not a single model; the portfolio is a verifier/search system.
- 541–600 was used to gate v1/v3/v4; specialist rows are selection-aware.
- MBPP-trained specialists do not beat Qwen2.5-1.5B raw pass@1.
- Adapters are not publicly released; do not publish them without approval.
- No AGI or autonomous self-improvement claim.

## Release checklist

- [x] Agent train/holdout/fresh gate: 12/12.
- [x] External A 22/30 and B 18/30 with repair.
- [x] Runner end-to-end smoke: base 0/0, v1 1/1, verified fix returned.
- [x] Model card: `docs/MODEL_CARD_CODING_PORTFOLIO.md`.
- [x] Adapters staged privately: `byjameson/atom-zero-coding-portfolio`
  (private HF repo, 14 files).
- [x] VM package tests: **1996 passed / 20/20** benchmark.
- [x] Quickstart: `docs/QUICKSTART_CODING_PORTFOLIO.md`.
- [ ] Decide whether to make the adapters public.
