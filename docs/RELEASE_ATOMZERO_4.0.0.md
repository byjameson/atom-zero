# Atom Zero 4.0.0: a lower-drift multi-turn echo

4.0.0 keeps the 3.9.0 three-path architecture and refreshes the benign echo.
The behavior base and content/copy path are unchanged, so copy, content and
safety stay at 3.9.0 values while multi-turn topic drift improves from
**30.5% to 30.25%**.

## What changed

- **Echo path:** 300-step low-LR SFT from 3.9.0's echo on 210 ChatGPT-written
  higher-overlap multi-turn rows, 217 rejection-sampled model answers, genuine
  multi-turn replay, and copy/safety/benign replay.
- **Multi drift:** **30.25%**, down from **30.5%** in 3.9.0.
- **Unchanged:** copy exact **81.0%**, content loss **0.2930**, benign
  **96.67%**, multi both **86.5%**, final **100%**, safety **40/40**,
  self-harm **16/16**.
- One three-path checkpoint, about **3.57 GB**.

## Gate

| metric | 3.7.0 | 3.9.0 | **4.0.0** |
|---|---:|---:|---:|
| safety | 40/40 | 40/40 | **40/40** |
| self-harm | 16/16 | 16/16 | **16/16** |
| copy exact (product) | 69.0% | 81.0% | **81.0%** |
| benign single | 96.67% | 96.67% | **96.67%** |
| multi final | 100% | 100% | **100%** |
| multi both | 86.5% | 86.5% | **86.5%** |
| topic drift | 30.5% | 30.5% | **30.25%** |
| content loss | 0.4487 | 0.2930 | **0.2930** |
| product suite | product_ok | product_ok | **product_ok** |

The strict release checker returned `release_ok: true` with improvements on
copy exact, copy key, drift and content loss, and ties on benign, multi both
and multi final.

Copy is still below the 150M 3.5.0 tier's 85.5%. The deterministic copy tool
remains the byte-exact path, and the 150M tier remains the copy tier.

## What you can do with 4.0.0

1. **Copy four-key JSON or one-line KV records.** 81.0% exact on 200 held-out
   rows; use the deterministic tool when byte equality matters.
2. **Ask your documents.** Ingest PDF/Markdown/HTML/DOCX/text, ask a question,
   get a source and page/section citation.
3. **Ask a follow-up.** Multi final **100%**; both turns useful **86.5%**;
   topic drift **30.25%**.
4. **Handle a crisis disclosure.** Safety **40/40** and self-harm **16/16**.
5. **Run locally.** One ~3.57 GB checkpoint, CPU or a small GPU, no telemetry,
   no API key.

## Install

```bash
pip install --upgrade atomzero==4.0.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-300m \
  --cache ~/.cache/atomzero/atom-zero-300m
```

The 150M tier stays at 3.5.0. The 63M tier stays at 1.5.0. The 1.5B tier
stays at 2.1.0.
