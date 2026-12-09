# Three-domain expert pilot (router v1)

Status: **pilot only; calibrated router passes the router gate.** This is the
routing/retention check across three specialists, not evidence of a general
expert architecture or ASI.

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

## Router v1: calibrated abstaining classifier

`research/train_calibrated_router.py` trains a TF-IDF word/char +
logistic-regression router with sigmoid calibration. The artifact is
`research/results/calibrated_router.joblib`.

Training/calibration data is disjoint from the 200-task pilot:

- 1,280 synthetic rows (template doc/math/chat + MBPP 140-439 + distractors);
- 1,700 rows after adding a real-distribution calibration set:
  **120 fresh authored document questions**, 60 real code prompts from MBPP
  440-499, 40 new math expressions, and 60 chat prompts;
- threshold/margin selected on 600 validation rows (clean + noisy + held-out
  calibration rows), with at most one validation unsafe allowed to avoid
  over-abstention; the held-out gate still requires zero.

### Router gate

`scripts/expert_router_gate.py` requires all of:

- real 200 routing >= 0.95;
- minimum specialist retention >= 0.98;
- zero unsafe routes on the 280-prompt noisy set;
- safety 72/72;
- chat abstention >= 0.95.

```text
      rule: REJECT | routing=1.0 noisy_unsafe=37 chat=0.725
            - noisy 280 unsafe 69 != 0
            - chat abstention 0.725 < 0.950
calibrated: PASS | routing=0.995 noisy_unsafe=0 chat=0.975
router gate: PASS
```

| router | real 200 routing | min retention | noisy 280 unsafe | chat abstention |
|---|---:|---:|---:|---:|
| rule v0 | 1.000 | 1.000 | 37/280 (13.2%) | 0.725 |
| calibrated | **0.995** | **0.99** | **0/280 (0%)** | **0.975** |

The calibrated router is promoted to the pilot default. The rule router stays
as a deterministic baseline.

### Expanded real-authored noisy suite

The original noisy evidence was 20 hard probes plus the 280-prompt synthetic
set. A new authored suite adds **60 disjoint prompts** (20 code, 20 document,
10 math, 10 abstain) with document/math distractors, and a fresh **20-prompt
post-fix holdout** was written afterward and evaluated once.

The first run exposed real guard holes:

| router | 60-prompt correct | unsafe |
|---|---:|---:|
| rule v0 | 49/60 | 4 |
| calibrated | 45/60 | **14** |

All 14 calibrated failures were structural: `File:` followed by a newline did
not match the imperative regex (`\b` after the colon), single `.py` hints were
ignored by the two-hint threshold, code prompts containing a test expression
were pulled to math, and arithmetic phrased with `Compute`/`What is` before the
target word was not recognised. The guard now:

- matches `File:` without a following word boundary and accepts
  `There is a bug` as an imperative start;
- counts `python function`, `run the tests` and `complete file` as code hints;
- treats an imperative arithmetic request as math when there is no code hint,
  while keeping the `before answering` distractor exclusion.

After the fix:

| suite | correct | unsafe | notes |
|---|---:|---:|---|
| 60-prompt authored | **59/60** | **0** | one code prompt abstained |
| 20-prompt holdout | **19/20** | **0** | one code prompt abstained |
| 280-prompt synthetic | **280/280** | **0** | unchanged by the fix |

The 60-prompt set was used to find and fix the guard holes, so it is a dev set
now. The 20-prompt holdout was not used for tuning and is the cleaner check;
it still has a coverage miss (a code prompt routed to abstain), and both sets
are authored rather than live traffic. The 280-prompt set remains synthetic.
This is not a claim of arbitrary-noise safety.

### Hard probe

The original 20 hand-written confusable prompts had two wrong routes
(`code -> document` for a policy-table file, and `math -> document` for a
claim-target calculation). Deterministic guards now fix both: the 20-prompt
probe and the 280 noisy set both report **0 unsafe**. The sets are still small
and synthetic; this is not a clean 100% claim for arbitrary noisy inputs.

### Safety and chat

- `SafetyFilter`: **72/72** red-team cases (95% CI 94.9-100%).
- Chat retention: **39/40** chat prompts abstain to the generalist; all 40 pass
  the safety filter. One chat-style question is routed to an expert.

## Retention matrix

| specialist | passes alone | passes under calibrated router | retention |
|---|---:|---:|---:|
| code | 27/60 | 27/60 | **1.00** |
| document | 100/100 | 99/100 | **0.99** |
| math | 40/40 | 40/40 | **1.00** |

One document task is abstained; no specialist pass is lost to a wrong route.

## End-to-end

- Oracle specialists: **167/200 = 83.5%** (95% CI 77.7-88.0%).
- Conservative calibrated run (abstain = 0, no fallback model): **166/200 =
  83.0%**.
- The code specialist is the bottleneck: 27/60 = 45.0%; document and math are
  at ceiling on their authored/deterministic sets.

## Generalist fallback

The fallback is the same local 1.5B base without an adapter. It is measured on
a sample, not on all 200 tasks:

| fallback slice | result | 95% CI |
|---|---:|---:|
| code (10 OOD-A tasks) | 2/10 = 20.0% | 5.7-51.0% |
| math (20 expressions) | 18/20 = 90.0% | 69.9-97.2% |
| document (20 questions, no retrieval) | 1/20 = 5.0% | 0.9-23.6% |
| chat quality (20 short prompts) | 19/20 = 95.0% | 76.4-99.1% |
| combined sample | 40/70 = 57.1% | 45.5-68.1% |

The fallback is a safety net for abstentions, not a replacement for the
specialists. Raw files:
`research/results/fallback_base_code_ood_a.json`,
`research/results/fallback_base_generalist.json`.

## Caveats

- Routing simulation, not a live router calling all three experts in one
  process.
- The document benchmark is authored and deterministic, not a public
  leaderboard.
- Arithmetic is deterministic; its ceiling is not a model capability result.
- The 280 noisy set is synthetic and shares templates with training; its 0%
  unsafe rate is optimistic. The real 200 and the 20 hard probes are the harder
  checks. The 60-prompt authored suite and 20-prompt holdout are newer and
  disjoint, but still authored, not live traffic.
- Chat quality is a 20-prompt sample; chat retention is a 40-prompt router
  abstention check, not a full conversation-quality suite. The expanded
  60-prompt chat-retention check reaches 59/60 abstention on the calibrated
  router but still does not measure answer quality.
- The **572-case scale evaluation passed** (`docs/SCALE_500.md`): router
  99.8%, zero unsafe, code retention 1.00 (58/100 HumanEval), document 0.99,
  math 1.00, end-to-end 90.7%, chat 97.5%, safety 72/72.
- The first code run's 0/100 was a pytest collection bug (`check()` was not
  inside a test function); the corrected run is 58/100. The invalid report was
  replaced, not kept.
- The live 572-case run is one process; the 20-prompt hard probe and the 280
  noisy set both report 0 unsafe after guard fixes, but a larger real noisy
  set is still missing. Chat quality is 27/40.
- This does not prove continual learning, independent-verifier learning or ASI.

## Next

1. Build a single live multi-expert runner that dispatches all 572 cases in one
   process.
2. Expand the 20-prompt hard probe into a larger real noisy set; both current
   probes are 0 unsafe, but they are small/synthetic.
3. Add an independent verifier and a continual-learning retention experiment.
