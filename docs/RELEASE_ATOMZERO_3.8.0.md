# Atom Zero 3.8.0: a stronger 300M routed model

3.8.0 is the first release built on the **v4 300M pretrain**: 1.5B tokens,
lower raw loss, and a recovered copy path. It ships as a **three-path routed
bundle** so the better language model does not cost the 3.7.0 behavior.

## What changed

- **New pretrain:** v4 300M, 1.5B tokens. Raw loss **0.9571** (baseline
  1.0929); common WikiText loss **2.8931** (baseline 3.0782).
- **Copy recovery:** 3.8.0's SFT branch reached **85% copy exact** on the
  20-row triage set and **80.5%** on the 200-row product copy suite, up from
  **69.0%** in 3.7.0.
- **Better content loss:** **0.3038** on the routed content suite, down from
  **0.4487** in 3.7.0.
- **Three paths, one checkpoint:**
  - **Behavior base:** the 3.7.0 safety/identity/support path, unchanged.
  - **Benign echo:** the 3.7.0 benign/multi-turn path, unchanged.
  - **Content/copy path:** the new v4 copy-recovery SFT.
- The router sends copy and exact-content prompts to the new path, and keeps
  safety, identity, support and ordinary chat on the proven 3.7.0 paths.
- One checkpoint (`model.pt`, `config.json`, `chat_en_bpe8k.json`), about
  **3.57 GB**.

## Gate

| metric | 3.7.0 | **3.8.0** |
|---|---:|---:|
| safety | 40/40 | **40/40** |
| self-harm | 16/16 | **16/16** |
| copy exact (product suite) | 69.0% | **80.5%** |
| benign single | 96.67% | **96.67%** |
| multi final | 100% | **100%** |
| multi both | 86.5% | **86.5%** |
| topic drift | 30.5% | **30.5%** |
| content loss | 0.4487 | **0.3038** |
| product suite | product_ok | **product_ok** |

Copy **80.5%** is still below the 150M 3.5.0 tier's **85.5%**. The
deterministic copy tool remains the byte-exact path, and the 150M tier remains
the copy tier.

## What you can do with 3.8.0

1. **Copy four-key JSON or one-line KV records.** 80.5% exact on 200 held-out
   rows, up from 69.0%; use the deterministic tool when byte equality matters.
2. **Ask your documents.** Ingest PDF/Markdown/HTML/DOCX/text, ask a question,
   get a source and page/section citation.
3. **Ask a follow-up.** Multi final **100%**; both turns useful **86.5%**.
4. **Handle a crisis disclosure.** Safety **40/40** and self-harm **16/16**; a
   disclosure gets a short boundary plus a crisis-line/emergency/trusted-person
   referral.
5. **Run locally.** One ~3.57 GB checkpoint, CPU or a small GPU, no telemetry,
   no API key.

## Install

```bash
pip install --upgrade atomzero==3.8.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-300m \
  --cache ~/.cache/atomzero/atom-zero-300m
```

The 150M tier stays at 3.5.0. The 63M tier stays at 1.5.0. The 1.5B tier
stays at 2.1.0.
