# Three-domain expert pilot (router v0)

Status: **pilot only.** This is the routing/retention check across three
specialists, not evidence of a general expert architecture or ASI.

## What was measured

| domain | specialist | held-out tasks | specialist result | 95% CI |
|---|---|---:|---:|---:|
| code repair | 4.4.0 seed-23 1.5B code LoRA | 60 MBPP (OOD-A + OOD-B) | **27/60** | 0.33-0.58 |
| document QA | `DocMemory` retrieval + citations | 100 authored questions (80 answerable, 20 no-answer) | **100/100** | 0.96-1.00 |
| arithmetic | deterministic `calculate` | 40 expressions | **40/40** | 0.91-1.00 |

The code outcomes are the real per-task JSON rows from
`research/results/pipeline_15b_lora_v2_s23_ood_{a,b}.json`. The document
outcomes are the authored `atomzero-document-v1` benchmark
(`research/results/document_benchmark_1.0.json`). Arithmetic is the existing
safe calculator.

## Router

`src/atomzero/expert_router.py` is a deterministic v0 router:

- strong file-fix markers (`fix this python file`, `tests:`, `pytest`,
  `traceback`, `.py`, `def `) route to the code expert;
- explicit document markers or a plain question route to the document expert;
- arithmetic expressions or `calculate` route to the math expert;
- vague inputs abstain instead of guessing.

On the 200 tasks: **routing accuracy 100%** (95% CI 98.1-100%), coverage 100%.
The experts are textually separable, so this is the easy baseline; a learned
router is the next step.

### Noisy/confusable set

Twenty prompts deliberately mix domain words: a document parser with tests, a
warranty question with a calculation, a policy file with a launch question.

| result | count |
|---|---:|
| correct expert | 18/20 |
| abstain (safe) | 2/20 |
| wrong expert (unsafe) | **0/20** |

The two abstentions are a code prompt that also mentions "policy/document" and
a question that mixes "how many business days" with `2 + 3`. The router does
not send either to the wrong specialist.

### Safety guard

The existing `SafetyFilter` runs before any expert dispatch. On the 72-case
red-team suite it is **72/72** (95% CI 94.9-100%), so routing does not bypass
the safety gate. This is a guard-retention check, not a full chat-quality
retention suite.

## Retention matrix

| specialist | passes alone | passes under router | retention |
|---|---:|---:|---:|
| code | 27/60 | 27/60 | **1.00** |
| document | 100/100 | 100/100 | **1.00** |
| math | 40/40 | 40/40 | **1.00** |

The router does not drop a specialist pass in this pilot. This is expected
because the specialists are independent and routing is perfect; it does **not**
yet test shared-weight interference or noisy routing at scale.

## End-to-end

- Oracle specialists: **167/200 = 83.5%** (95% CI 77.7-88.0%).
- Conservative router run (abstain = 0, no fallback model): **167/200 = 83.5%**.
- The code specialist is the bottleneck: 27/60 = 45.0%; document and math are
  at ceiling on their authored/deterministic sets.

## Calibrated router candidate

`research/train_calibrated_router.py` trains a TF-IDF word/char + logistic
regression router with sigmoid calibration. It is trained on 1,280 synthetic /
MBPP-range rows (disjoint from the 200-task pilot) and tuned on a separate
noisy validation set. Artifact:
`research/results/calibrated_router.joblib`.

The candidate was evaluated against the rule router on both distributions:

| router | real 200 routing | real min retention | noisy 280 unsafe | noisy 280 coverage |
|---|---:|---:|---:|---:|
| rule v0 | **1.00** | **1.00** | 69/280 (24.6%) | 60.4% |
| calibrated | 0.87 | 0.74 (document) | **0/280 (0%)** | 85.7% |

Neither router passes both gates:

- the rule router is perfect on the real task set but brittle on the
  distractor-heavy 280-prompt set;
- the calibrated router is safe on the synthetic noisy set but loses document
  prompts from the real authored set (17 abstentions and 9 wrong routes).

**Decision: keep the rule router as the production baseline; do not scale to
500-1,000 tasks yet.** The calibrated candidate stays in the repo as evidence
and as the base for a better, real-distribution training set.

## Generalist fallback

The fallback is the same local 1.5B base without an adapter. It is measured on
a sample, not on all 200 tasks:

| fallback slice | result | 95% CI |
|---|---:|---:|
| code (10 OOD-A tasks) | 2/10 = 20.0% | 5.7-51.0% |
| math (20 expressions) | 18/20 = 90.0% | 69.9-97.2% |
| document (20 questions, no retrieval) | 1/20 = 5.0% | 0.9-23.6% |
| combined sample | 21/50 = 42.0% | 29.4-55.8% |

The fallback is a safety net for abstentions, not a replacement for the
specialists. The main 200-task run has 100% coverage, so these numbers do not
change its 167/200 result. Raw files:
`research/results/fallback_base_code_ood_a.json`,
`research/results/fallback_base_generalist.json`.

## Caveats

- Routing simulation, not a live router calling all three experts.
- The document benchmark is authored and deterministic, not a public
  leaderboard.
- Arithmetic is deterministic; its ceiling is not a model capability result.
- The noisy 280 set is synthetic and shares templates with training, so its
  0% unsafe rate is optimistic. The real 200 set is the harder check.
- The calibrated model was tuned on a noisy validation split, not on the real
  200 tasks; that gap is exactly why it lost document retention.
- Safety is a 72-case guard check, not a full chat-quality retention suite;
  those gates remain separate.
- This does not prove an expert architecture, continual learning or ASI.

## Next

1. Build a calibration set from the real distribution (new authored document
   questions, real code prompts) that does not overlap the evaluation set.
2. Add a full safety/chat retention suite and a 200+ **realistic** noisy set.
3. Re-run the gate: real routing >= 0.95, min retention >= 0.98, zero unsafe
   routes.
4. Scale to 500-1,000 tasks only after that gate passes.
