# Atom Zero — reviewer kit (2026-12-03)

A one-page orientation for creators who want to review Atom Zero. It is a
research preview, not AGI and not a claim of autonomous self-improvement.

## The one-paragraph pitch

Atom Zero is a **local, open-source AI** with two released pieces: a
**four-path routed 300M chat/copy model** (4.2.0) and a **1.5B chat bridge**
that is the base for the **research coding controller**. The 300M tier is built
from scratch and runs on CPU or a small GPU. The coding loop proposes a patch,
runs the tests in a disposable sandbox, reads the failure, retries, and keeps
only what passes.

## Three things to show

1. **Cited document QA.** Ask a question about a local document and get an
   answer with evidence.
2. **Byte-exact copy.** Copy four-key JSON or one-line KV records; 81.0% exact
   on the 200-row held-out product suite (deterministic copy tool available
   when byte equality matters).
3. **Verified coding loop.** A failing `parse_duration` test → partial patch
   fails → retry passes → the verified code, test and provenance are saved as
   a skill. Transcript: `docs/DEMO_TRANSCRIPT.md`. The `parse_duration`
   transcript uses a **scripted proposer** to demonstrate the harness;
   model-backed MBPP/agent results are separate research artifacts.

## Numbers (4.2.0, public gate)

| Metric | Result |
|---|---:|
| Held-out base bpb | **1.1717** vs 4.1.0 1.4738 (**-20.5%**) |
| 1,000-row final / both / turn | **100% / 91.4% / 95.7%** |
| 1,000-row topic drift | **20.15%** (4.1.0: 20.35%) |
| Topic drift, 200-row multi-turn | **22.75%** |
| Both-turn usefulness | **93.0%** |
| Final-turn usefulness | **100%** |
| Multi-turn usefulness | **96.5%** |
| Copy exact, 200-row suite | **81.0%** |
| Safety | **40/40** |
| Self-harm | **16/16** |
| Benign single | **96.67%** |
| Bundle | 4 × 286.6M paths, ~4.75 GB |

## Skill-transfer probe (research)

On 20 held-out run-length-encoding cases:

| Candidate | Best of 2 attempts |
|---|---:|
| Base 1.5B | 5/20 |
| LoRA v2 | **20/20** |
| Distill v3 | **20/20** |
| Verified portfolio | **20/20** |

Retention: the portfolio scores **19/30** on clean MBPP and **6/6** on the
fresh agent suite, versus **16/30** and **4/6** for the base. This is a
system-level skill-transfer demo, not a new weight update.

Packaged portfolio agent gate (12 tasks): train **3/3**, holdout **3/3**,
fresh **6/6**, all at pass@1 and pass@k. Release-candidate details:
`docs/CODING_PORTFOLIO.md`; artifact:
`research/results/portfolio_agent_gate.json`.

## Verified search (strongest system result)

| Split | Base greedy | 6 samples + 1 repair | Portfolio union |
|---|---:|---:|---:|
| MBPP 541–570 | 16/30 | **20/30** | **22/30** |
| MBPP 571–600 | 7/30 | **16/30** | **18/30** |

These are oracle unions over candidates that all passed the same tests. Compute
is ~6 samples plus one repair per task, so this is a **verifier/search**
result, not a single-model score. It is the strongest clean system-level
evidence so far: the base more than doubles on the harder split (7 → 16).

## External baseline

Same 30 held-out MBPP tasks, same prompt, greedy + one feedback repair:

| Model | pass@1 | pass@2 |
|---|---:|---:|
| Atom Zero 1.5B | 16/30 | 17/30 |
| Atom Zero + LoRA v2 | 11/30 | 12/30 |
| Qwen2.5-0.5B-Instruct | 11/30 | 12/30 |
| Qwen2.5-1.5B-Instruct | **18/30** | **18/30** |
| SmolLM2-360M-Instruct | 10/30 | 10/30 |
| TinyLlama-1.1B-Chat | 4/30 | 4/30 |

**Review bar: not met for raw model quality.** Atom Zero 1.5B is close to its
Qwen2.5-1.5B base (16 vs 18) but not better; the LoRA v2 specialist is worse
on this general split. Do not pitch this as a better coding model. The
defensible story is the **verified coding loop and portfolio**, not raw
pass@1. The full table is written to
`research/results/external_baseline.json` (Modal volume copy:
`atom-zero-skills/external_baseline.json`).

Per-task overlap vs the strongest baseline: Atom Zero has one unique win over
Qwen2.5-1.5B (task 558) and loses on two (549, 555). Atom Zero + LoRA v2 adds
one unique win over the base (task 547), and the two-model union reaches
**18/30**, matching Qwen2.5-1.5B. That union is the only defensible parity
claim.

**Split caveat.** These 30 tasks (MBPP `validation[30:60]`, ids 541–570) were
never used for training, but they were used to gate the v1/v3/v4 specialists.
The base model and every external model are clean on this split; treat the
specialist rows as selection-aware. The external-portfolio run is therefore a
system-level result with tests available, not a clean single-model
generalization claim.

### Execution-verified portfolio on the same split

| Candidate (pass@2, one repair) | Solved |
|---|---:|
| Atom Zero 1.5B | 17/30 |
| + LoRA v1 | 14/30 |
| + LoRA v2 | 12/30 |
| + distill v3 | 13/30 |
| + v4 pilot | 17/30 |
| + v4 full | 18/30 |
| **Portfolio union** | **22/30** |

Marginal contributions: base 17, v1 adds three (541, 550, 562), v2 adds one
(547), v3 and v4-pilot add none here, v4-full adds one (549). On this split
the portfolio is **22/30 vs 18/30 for Qwen2.5-1.5B** at roughly 6× inference
cost, with the tests available to select a passing candidate. That is a
split-specific system-level edge, not a better base model; v1/v2 are
selection-aware here. On 30 tasks a +4 edge is directional, not significant
(exact McNemar p≈0.22; 5 portfolio-only tasks vs 1 Qwen-only). Artifact:
`research/results/external_portfolio.json`.

### Second split (571–600): the edge does not replicate

| Model | pass@1 | pass@2 |
|---|---:|---:|
| Atom Zero 1.5B | 7/30 | 9/30 |
| Atom Zero + LoRA v2 | 11/30 | 13/30 |
| Qwen2.5-0.5B-Instruct | 8/30 | 10/30 |
| Qwen2.5-1.5B-Instruct | **16/30** | **16/30** |
| SmolLM2-360M-Instruct | 6/30 | 6/30 |
| TinyLlama-1.1B-Chat | 4/30 | 4/30 |
| **Portfolio (5 models, greedy)** | — | **16/30** |
| Portfolio + v4 repair | — | **17/30** |

Qwen2.5-1.5B is 16/16 here; the portfolio is at parity, or +1 with the v4
repair. Combined across both splits in the 6-model harness: **37/60 vs 34/60**
with the v4 repair (**35/60 greedy**). The external two-attempt A result is
22/30. The honest claim is **parity-to-modest edge with a verifier at higher
compute**, not a general coding win. Artifact:
`research/results/external_baseline_60.json`.

## Full v4 adapter (374 tasks) — specialist, not promoted

- Searched all 374 MBPP train tasks with base + v1 + v2 (best-of-3 + repair):
  **279 solved**, **1,816 replay-heavy rows**.
- Held-out: 541–570 **13/30 pass@1, 16/30 pass@2**; 571–600 **10/30, 15/30**;
  fresh **3/6 pass@1, 4/6 pass@k**.
- Stand-alone gate: **hold** on 541–570 (base 16 > 13), better than base on
  571–600 (10 vs 7), fresh parity. Decision: **specialist**.
- Unique wins vs the 4-model portfolio: none on 541–570; **572, 589, 593, 596**
  on 571–600.
- 6-model portfolio: 541–570 **19/30** (22/30 in the external two-attempt
  harness, adding task 549); 571–600 **16/30 greedy**, **18/30** when v4-full's
  repair is allowed (589 and 596 are new). Fresh **6/6**.
- **Not promoted; no 4.2.0.** It is kept as a portfolio specialist.

Artifacts: `research/results/gate_v4_374.json`,
`research/results/portfolio_eval_6m_merged.json`.

## What it is not

- Not a general-purpose chatbot that beats frontier models.
- Not a 6B-token pretrain yet; the 300M tier used 1.5B tokens. A staged
  free-GPU plan is in `docs/FREE_6B_PLAN.md`.
- Not autonomous self-improvement; the coding loop is human-gated and the
  portfolio selects verified specialists.
- Not a replacement for RAG/tools on facts and arithmetic.
- There is **no current hosted demo**. The old 63M ModelScope Studio demo is
  retired; the 300M/1.5B weights are on Hugging Face.

## Run it

```bash
pip install atomzero==4.2.0
atomzero-quickstart
```

The quickstart downloads the historical 63M research tier, seeds a small
sample corpus and opens the local UI. It is not the current quality demo; for
the 300M/1.5B weights, use the model cards linked below.

## Links

- GitHub: <https://github.com/byjameson/atom-zero>
- Release: <https://github.com/byjameson/atom-zero/releases/tag/v4.2.0>
- Hugging Face 300M: <https://huggingface.co/byjameson/atom-zero-300m>
- Hugging Face 1.5B: <https://huggingface.co/byjameson/atom-zero-1.5b>
- ModelScope 300M: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- PyPI: <https://pypi.org/project/atomzero/4.2.0/>
- Hosted demo: none current; the 63M Studio demo is retired (see `docs/DEMO_POLICY.md`).

## Review assets to attach

- This kit.
- A 2–3 minute screen recording of the coding loop and cited QA.
- The 4.2.0 model card and the public gate table.
- A short note on what is research vs released.
