# Support Atom Zero

Atom Zero is developed on a 6 GB laptop GPU. Donations go toward compute,
larger evaluation runs, document/data work and release maintenance.

There is no paid support, token, or investment offer. Donations do not buy
influence over results, reviews or roadmap decisions.

## GitHub Sponsors (preferred)

Monthly or one-time via GitHub: <https://github.com/sponsors/byjameson>

The current goal is **$10,000/month** to fund Atom Zero full-time:

- about $5,000: one full-time researcher
- about $3,000: rented GPU time for distillation, upcycling and sweeps
- about $1,000: data, storage and release infrastructure
- about $1,000: safety review, documentation and community

## What the next $10k funds

- **Verifier coverage:** more exact-format families and a more robust prompt
  parser, each gated on a fresh frozen holdout before release.
- **Agent product wiring:** typed conversation memory, deterministic hybrid
  retrieval and a human-gated tool loop connected to the local chat server.
- **The 6B-token v6 run:** the base budget the 1.5B pilot did not have, on
  rented GPUs.
- **Safety review:** fresh benign-notice and hard-harm holdouts before any
  router or raw adapter ships.
- **Reproducible releases:** PyPI, GitHub, Hugging Face, ModelScope, posts and
  verification on every 0.1.

Recent progress: **4.11.0** is a filtered repair + bounded-retry verifier
pipeline (4.8.0 base + v14 format + v16 hard specialist). Fresh holdout49:
**64/65** vs base **48/65** and repair baseline **61/65**, targeted five
**24/25**, unknown **5/5**. Deterministic repairs cover lowercase, JSON,
bullets, exact echo, word/sentence limits, arithmetic and contains-all
morphology; bounded benign retries cover JSON, min-words and min-items. Chat and
safety stay on 4.8.0 (**39/40** holdout7). The raw adapters are unsafe without
the safety layer; there is no ASI/RSI or general-safety claim. The **4.8.0**
base adapter and **4.5.0** identity adapter remain available, and the **4.4.0**
code LoRA is still the coding tier.

Tiers start at **$5/month**, with higher tiers for labs and compute partners;
one-time tiers are also available. GitHub Sponsors is the lowest-friction option
and the one that shows up on the repository. Donations do not buy influence over
results, reviews or roadmap decisions.

## Crypto

- **EVM-compatible networks** (Ethereum, BNB Smart Chain, Polygon, Optimism,
  Arbitrum One, Base, Avalanche C-Chain):
  `0xa4dEc84Fe6F13c8A3b8707446D6892a6E272285c`
- **Solana:**
  `EDqs8w4JkS5vAAfxmsB7fAQwoauEYufYXvMWFW9aYPdc`
- **Bitcoin:**
  `bc1qsq4mdtf0dlfvppllqwdaknxrq6xkjgsrx6ctgm`

Double-check the network and the full address before sending; crypto transfers
are irreversible. The EVM address is checksum-cased; copy it exactly.

Questions or collaboration: **gokhancava@gmail.com** ·
[GitHub](https://github.com/byjameson/atom-zero).
