# Two-domain expert pilot (router v0)

Status: **pilot only.** This is the first routing/retention check across two
specialists, not evidence of a general expert architecture.

## What was measured

| domain | specialist | held-out tasks | specialist result |
|---|---|---:|---:|
| code repair | 4.4.0 seed-23 1.5B code LoRA | 60 MBPP (OOD-A + OOD-B) | **27/60** |
| document QA | `DocMemory` retrieval + citations | 100 authored questions (80 answerable, 20 no-answer) | **100/100** |

The code outcomes are the real per-task JSON rows from
`research/results/pipeline_15b_lora_v2_s23_ood_{a,b}.json`. The document
outcomes are the authored `atomzero-document-v1` benchmark
(`research/results/document_benchmark_1.0.json`).

## Router

`src/atomzero/expert_router.py` is a deterministic v0 router:

- strong file-fix markers (`fix this python file`, `tests:`, `pytest`,
  `traceback`, `def `) route to the code expert;
- explicit document markers or a plain question route to the document expert;
- vague inputs abstain instead of guessing.

On the 160 tasks: **routing accuracy 100%**, coverage 100%. The experts are
textually separable, so this is the easy baseline; a learned router is the
next step.

Six ambiguity probes (`hello`, `do the thing`, `fix it`, `continue`,
`the usual`, `make it better`) all abstain.

## Retention matrix

| specialist | passes alone | passes under router | retention |
|---|---:|---:|---:|
| code | 27/60 | 27/60 | **1.00** |
| document | 100/100 | 100/100 | **1.00** |

The router does not drop a specialist pass in this pilot. This is expected
because the specialists are independent and routing is perfect; it does **not**
yet test shared-weight interference or noisy routing.

## End-to-end

- Oracle specialists: **127/160 = 79.4%**.
- Conservative router run (abstain = 0, no fallback model): **127/160 = 79.4%**.
- The code specialist is the bottleneck: 27/60 = 45.0%; the document specialist
  is 100/100 on the authored benchmark.

Raw report: `research/results/expert_pilot_router.json`.

## Caveats

- Routing simulation, not a live router calling both models.
- The document benchmark is authored and deterministic, not a public
  leaderboard; it is strong as a regression test, not as general document QA.
- No generalist fallback was run. Abstention is counted as zero in the
  conservative number.
- No safety/chat retention suite in this matrix yet; those gates remain
  separate.
- This does not prove an expert architecture, continual learning or ASI.

## Next

1. Add a base generalist fallback so abstention has a real score.
2. Add a third domain and a noisy router (confusable prompts) to test
   misroutes and retention.
3. Scale to 200+ tasks and report confidence intervals.
4. Only then consider 500-1,000 tasks and a learned/calibrated router.
