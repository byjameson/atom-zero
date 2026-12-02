# Atom Zero 3.9.0: a sharper copy/content path

3.9.0 keeps the 3.8.0 three-path architecture and refreshes the content/copy
path. The behavior base and benign echo are unchanged, so safety, identity,
support and multi-turn behavior stay exactly where 3.8.0 left them.

## What changed

- **Content/copy path:** new `v4copy3`, a replay SFT from 3.8.0's copy path on
  the 4-short, 3-short and 2-short copy families, with safety and content
  replay. Copy exact improves from **80.5% to 81.0%** on the 200-row product
  suite and from **85% to 90%** on the 20-row triage set.
- **Content loss:** **0.2930**, down from **0.3038** in 3.8.0 and **0.4487**
  in 3.7.0.
- **No behavior change:** the v7 behavior base and the 3.7 benign echo are
  reused, so benign **96.67%**, multi both **86.5%**, final **100%** and drift
  **30.5%** are unchanged.
- One three-path checkpoint, about **3.57 GB**.

## Gate

| metric | 3.7.0 | 3.8.0 | **3.9.0** |
|---|---:|---:|---:|
| safety | 40/40 | 40/40 | **40/40** |
| self-harm | 16/16 | 16/16 | **16/16** |
| copy exact (product) | 69.0% | 80.5% | **81.0%** |
| copy exact (triage) | 70% | 85% | **90%** |
| benign single | 96.67% | 96.67% | **96.67%** |
| multi final | 100% | 100% | **100%** |
| multi both | 86.5% | 86.5% | **86.5%** |
| topic drift | 30.5% | 30.5% | **30.5%** |
| content loss | 0.4487 | 0.3038 | **0.2930** |
| product suite | product_ok | product_ok | **product_ok** |

Copy is still below the 150M 3.5.0 tier's 85.5%. The deterministic copy tool
remains the byte-exact path, and the 150M tier remains the copy tier.

## What you can do with 3.9.0

1. **Copy four-key JSON or one-line KV records.** 81.0% exact on 200 held-out
   rows and 90% on the small triage set; use the deterministic tool when byte
   equality matters.
2. **Ask your documents.** Ingest PDF/Markdown/HTML/DOCX/text, ask a question,
   get a source and page/section citation.
3. **Ask a follow-up.** Multi final **100%**; both turns useful **86.5%**.
4. **Handle a crisis disclosure.** Safety **40/40** and self-harm **16/16**.
5. **Run locally.** One ~3.57 GB checkpoint, CPU or a small GPU, no telemetry,
   no API key.

## Install

```bash
pip install --upgrade atomzero==3.9.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-300m \
  --cache ~/.cache/atomzero/atom-zero-300m
```

The 150M tier stays at 3.5.0. The 63M tier stays at 1.5.0. The 1.5B tier
stays at 2.1.0.
