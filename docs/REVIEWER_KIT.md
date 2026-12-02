# Atom Zero — reviewer kit (2026-12-02)

A one-page orientation for creators who want to review Atom Zero. It is a
research preview, not AGI and not a claim of autonomous self-improvement.

## The one-paragraph pitch

Atom Zero is a **local, open-source AI** with two released pieces: a
**three-path routed 300M chat/copy model** (4.1.0) and a **1.5B chat bridge**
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
   a skill. Transcript: `docs/DEMO_TRANSCRIPT.md`.

## Numbers (4.1.0, public gate)

| Metric | Result |
|---|---:|
| Topic drift, multi-turn | **22.75%** (from 30.25%) |
| Both-turn usefulness | **93.0%** |
| Final-turn usefulness | **100%** |
| Multi-turn usefulness | **96.5%** |
| Copy exact, 200-row suite | **81.0%** |
| Safety | **40/40** |
| Self-harm | **16/16** |
| Benign single | **96.67%** |
| Bundle | 3 × 286.6M paths, ~3.57 GB |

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
| **Portfolio union** | **21/30** |

Marginal contributions: base 17, v1 adds three (541, 550, 562), v2 adds one
(547), v3 and v4-pilot add none on this split. On this split the portfolio is
**21/30 vs 18/30 for Qwen2.5-1.5B** at roughly 5× inference cost, with the
tests available to select a passing candidate. That is a split-specific
system-level edge, not a better base model; v1/v2 are selection-aware here.
On 30 tasks a +3 edge is directional, not significant (exact McNemar p≈0.45;
5 portfolio-only tasks vs 2 Qwen-only). Artifact:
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
repair. Combined across both splits: **37/60 vs 34/60** (38/60 with repair).
The honest claim is **parity-to-modest edge with a verifier at ~5× compute**,
not a general coding win. Artifact:
`research/results/external_baseline_60.json`.

## What it is not

- Not a general-purpose chatbot that beats frontier models.
- Not a 6B-token pretrain yet; the 300M tier used 1.5B tokens. A staged
  free-GPU plan is in `docs/FREE_6B_PLAN.md`.
- Not autonomous self-improvement; the coding loop is human-gated and the
  portfolio selects verified specialists.
- Not a replacement for RAG/tools on facts and arithmetic.
- The live ModelScope Studio is the **63M CPU demo**; the 300M/1.5B weights are
  on Hugging Face.

## Run it

```bash
pip install atomzero==4.1.0
atomzero-quickstart
```

The quickstart downloads the 63M demo, seeds a small corpus and opens the
local UI. For the 300M/1.5B weights, use the model cards linked below.

## Links

- GitHub: <https://github.com/byjameson/atom-zero>
- Release: <https://github.com/byjameson/atom-zero/releases/tag/v4.1.0>
- Hugging Face 300M: <https://huggingface.co/byjameson/atom-zero-300m>
- Hugging Face 1.5B: <https://huggingface.co/byjameson/atom-zero-1.5b>
- ModelScope 300M: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- PyPI: <https://pypi.org/project/atomzero/4.1.0/>
- Live 63M demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>

## Review assets to attach

- This kit.
- A 2–3 minute screen recording of the coding loop and cited QA.
- The 4.1.0 model card and the public gate table.
- A short note on what is research vs released.
