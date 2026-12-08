# Decentralized, humanity-owned AI: assessment and staged path

This is an assessment of the long-term vision: an open, local-first AI core;
an expert-model marketplace; a shared GPU network; a token for training,
rental, purchases and contributions; and a self-funding ecosystem governed by
its community. It is not a promise and not financial advice.

## 1. What is technically feasible today

Feasible now, with modest engineering:

- **Open local inference.** Atom Zero already runs on a 6 GB GPU; the 1.5B
  bridge and 300M routed tiers are local-first.
- **Expert adapters.** LoRA/QLoRA adapters are small (tens to hundreds of MB)
  and can be distributed with a manifest: base model hash, data statement,
  license, evaluation card, hardware requirements.
- **Federated fine-tuning.** Local LoRA training plus periodic aggregation
  (FedAvg / DiLoCo-style) works for modest models and non-IID data, with
  caveats.
- **Marketplace plumbing.** Registry, versioning, payments (fiat or credits),
  download accounting, reputation and dispute handling are ordinary web
  engineering.
- **Shared GPU scheduling.** Job queues, container isolation, spot pricing and
  provider payouts are well-understood; Vast/RunPod already do much of this.

Hard, not turnkey:

- **Verifying that a remote job was done correctly.** Redundant execution,
  challenge sampling, TEEs and fraud proofs each have cost or trust tradeoffs.
- **Decentralized training at scale.** Stragglers, bandwidth, heterogeneous
  hardware and adversarial gradients make this a research problem, not a
  product toggle.
- **Quality and safety of crowd-trained experts.** Evaluation, poisoning
  resistance and license compliance are harder than hosting files.
- **Token design that is useful, legal and non-speculative.**

## 2. Architecture

```text
Layer 0  Open core
         Atom Zero weights, tokenizer, runtime, harness, memory
         Apache-2.0; reproducible builds; model cards

Layer 1  Expert registry
         adapter + manifest + eval card + license + base hash
         signed artifacts; download accounting; revocation

Layer 2  Compute market
         job spec -> scheduler -> provider -> result
         verification: redundant runs / sampling / TEE where available
         payouts in fiat/credits first, token later

Layer 3  Training network
         local LoRA jobs; periodic aggregation; eval before merge
         contribution receipts; reputation and staking

Layer 4  Economy and governance
         payments, escrow, treasury, grants, dispute resolution
         foundation/cooperative; open RFCs; safety board
```

### Expert manifest (minimum)

```json
{
  "name": "tr-legal-qa-lora",
  "base": "byjameson/atom-zero-1.5b",
  "base_sha256": "...",
  "adapter_sha256": "...",
  "license": "Apache-2.0",
  "data_statement": "public + consented; no PII",
  "evals": {"heldout": 0.61, "safety": "pass", "harness": "..."},
  "hardware": {"min_vram_gb": 6},
  "author": "...",
  "signature": "..."
}
```

## 3. Verification is the hard currency

A decentralized compute market must answer: *did the provider actually run the
job, on the claimed model, without tampering?*

Options:

| method | cost | trust | notes |
|---|---|---|---|
| redundant execution (2-of-3) | 2-3x compute | low | simple, expensive |
| random challenge sampling | low | medium | catches lazy providers probabilistically |
| TEE / confidential GPU | hardware-bound | medium | not universally available; side channels |
| fraud proofs / optimistic | low steady-state | medium | needs a challenge window and bonded stake |
| ZK proofs of inference | very high | low | not practical for 1.5B+ today |

Pragmatic start: **redundant execution for high-value jobs + sampling for the
rest + bonded stake + reputation**. Do not claim “trustless” until the
verification actually covers the failure modes.

## 4. Economics

### Demand

- private local inference;
- domain experts (legal, medical triage, local languages, code);
- fine-tuning and evaluation;
- document/RAG workflows;
- agent runs (Cava Agent) with tool use.

### Supply

- GPU owners with idle capacity;
- data labelers and evaluators;
- adapter authors and maintainers;
- verification nodes.

### Unit economics

A shared GPU market competes with centralized clouds. Verification overhead is
the killer: 2x-3x replication can erase the price advantage. Therefore start
with **verification-light workloads** (eval, batch inference with sampling)
and move to high-value verified training later.

### Token

A token can coordinate payments and rewards, but token-first designs usually
fail:

- cold start: no demand, token has no floor;
- speculation and volatility make pricing GPU hours hard;
- regulatory exposure (securities, KYC/AML, tax) varies by jurisdiction;
- mercenary supply leaves when rewards fall;
- governance capture by large holders.

Better sequence:

1. fiat/credits and invoices;
2. reputation and escrow;
3. a **utility token** only after real demand and legal review, with:
   - payments for compute/expert access,
   - staking for quality/verification,
   - treasury grants,
   - no promise of profit, no buyback guarantees.

Do not design the token before the marketplace has revenue.

## 5. Governance

- **Foundation or cooperative** owns the trademark, treasury and safety
  process; the code stays open.
- **Open RFCs** for protocol changes; rough consensus and running code.
- **Safety board** with power to delist harmful experts; transparent appeals.
- **Dispute resolution** for compute jobs and expert quality.
- **Privacy:** local-first; no training on user data without explicit consent;
  data minimization; deletion and provenance.
- **Regulatory:** EU AI Act, GDPR, export controls, crypto rules; jurisdiction
  shopping is not a strategy.

## 6. Risks

1. **Token speculation** crowds out utility and invites regulators.
2. **Sybil / fake providers** game rewards.
3. **Model poisoning** in crowd-trained experts.
4. **Unsafe or illegal experts** in the marketplace.
5. **Privacy leakage** from “private” compute.
6. **Verification cost** makes the market uncompetitive.
7. **Governance capture** by whales or a single foundation.
8. **Energy and hardware centralization** recreate big-lab advantages.
9. **License contamination** in training data and adapters.
10. **Overclaiming** (“decentralized”, “trustless”, “humanity-owned”) before the
    mechanisms exist.

## 7. Opportunities

- Privacy-preserving local AI for people and small organizations.
- Underserved languages and domains where big labs see no market.
- Lower-cost inference from idle consumer GPUs.
- Open evaluation and reproducible model cards.
- A path for researchers and small teams to publish and earn from experts.
- A genuinely local agent (Cava Agent) with auditable memory and human-gated
  code changes.

## 8. Staged roadmap

### Phase 0 — open core (now)

- Atom Zero local runtime, model cards, reproducible eval.
- Cava Agent memory + harness.
- No token, no marketplace claims.

### Phase 1 — expert registry (6-12 months)

- Adapter manifest, signed artifacts, eval cards, licenses.
- Centralized registry with fiat/credits; download and revenue accounting.
- Quality gates and delisting policy.

### Phase 2 — cooperative compute (12-24 months)

- Job spec, scheduler, container isolation, payouts.
- Redundant execution for high-value jobs; sampling for the rest.
- Provider reputation and bonded stake.

### Phase 3 — federated training (24+ months)

- Local LoRA jobs, aggregation, eval-before-merge.
- Contribution receipts; reward distribution.
- Only now evaluate a utility token with legal counsel.

### Phase 4 — governance and scale

- Foundation/cooperative, open RFCs, safety board.
- Interoperability with other open model formats and compute networks.

## 9. What to build next in Atom Zero

1. **Expert manifest + registry client** — implemented as
   `atomzero.experts` (`docs/EXPERTS.md`): base hash, adapter hash, license,
   eval card, hardware.
2. **Job spec + verification receipt** — implemented as `atomzero.jobs`
   (`docs/JOBS.md`): deterministic command, artifact hashes, timeout,
   redundancy policy; provider signatures are the next slice.
3. **Cava Agent context provider** with model-in-the-loop evaluation —
   implemented; typed context 6/6 vs flat transcript 2/6 on six state-tracking
   cases.
4. **Two-domain expert pilot** — router v0 over 160 tasks, 100% routing
   accuracy, retention 1.00 for both specialists; see `docs/EXPERT_PILOT.md`.
5. **Reproducible eval runner** for adapters, so marketplace quality is
   measurable, not claimed.
6. **No token** until there is real demand, revenue and legal review.

## 10. Verdict

The vision is **directionally feasible but not in one step**. The model and
local runtime are the easy part; verification, incentives and governance are
the hard part. The fastest sustainable path is:

```text
open core -> expert registry -> cooperative compute -> federated training
-> token and full governance only after real usage
```

A token-first, “trustless” launch would likely centralize in practice, attract
speculation and fail the safety test. A staged, auditable build can reach the
same destination with a much higher chance of surviving.
