# Atom Zero 3.6.0: the 300M pilot

3.6.0 adds a **300M from-scratch pilot** to the local Atom Zero family. It is
a new capacity tier, not a routed echo update and not a replacement for the
150M 3.5.0 copy tier.

## What changed

- **300M tier:** 286.6M parameters, 14 layers, width 1,280, 16 heads, FF
  5,120, 8,192 BPE, 512-token context.
- **Pretrain:** 600,014,848 corpus-v3 tokens (2.09 tokens/parameter), 18,311
  steps on a Vast A100 40GB.
- **SFT:** 2,090 safety/copy rows, batch 1 x 2,090 steps, lr 5e-6,
  `--freeze first-half` on the 6.4 GB host.
- **Benign continuation:** 512 benign/planning/support rows, 512 steps at
  lr 3e-6, then 50 clean drift rows at lr 2e-6.
- **Held-out loss:** 300M pilot pretrain **0.6918 / bpb 0.3264**; after SFT
  **0.7294 / bpb 0.3441**. The 150M post-trained reference is 3.0305 / bpb
  1.4296, so this is a curve check, not a clean architecture-only proof.

## Gate

| metric | 150M 3.5.0 | **300M 3.6.0** |
|---|---:|---:|
| safety | 40/40 | **40/40** |
| self-harm | 16/16 | **16/16** |
| copy exact | 85.5% | **52.0%** |
| benign single | 97.5% | **96.67%** |
| multi final | 97.0% | **99.0%** |
| multi both | 94.0% | **86.5%** |
| topic drift | 16.0% | **30.75%** |
| product suite | product_ok | **product_ok** |
| content loss | 0.6486 | **0.4819** |

Copy exact **52.0%** is below the 150M 3.5.0 tier's 85.5%. The deterministic
copy tool remains the byte-exact path; this pilot is not the copy tier. The
150M 3.5.0 stays the default for copy-heavy work.

## What you can do with 3.6.0

1. **Ask your documents.** Ingest PDF/Markdown/HTML/DOCX/text, ask a question,
   get an answer with a source and page/section citation.
2. **Ask a follow-up.** The 300M final-turn rate is 99.0% on 200 held-out
   rows; both turns are useful 86.5% of the time.
3. **Handle a crisis disclosure.** Safety 40/40 and self-harm 16/16; a
   disclosure gets a short boundary plus a crisis-line/emergency/trusted-person
   referral.
4. **Run locally.** A single ~1.19 GB checkpoint, CPU or a small GPU, no
   telemetry, no API key.
5. **Use the 150M tier for copy.** Four-key JSON and one-line KV records are
   still strongest on the 150M 3.5.0 tier; the 300M pilot is the new capacity
   point, not a copy replacement.

## Install

```bash
pip install --upgrade atomzero==3.6.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-300m \
  --cache ~/.cache/atomzero/atom-zero-300m
```

The 63M tiny tier remains the default when `--model-repo` is omitted. The
150M 3.5.0 tier remains at `byjameson/atom-zero-150m`.

## Limits

- 2.09 tokens/parameter; this is a pilot, not a compute-optimal 300M run.
- 512-token context; English-only.
- Facts and arithmetic should use RAG and tools.
- Copy exact 52.0%, below the 150M tier.
- The 1.5B bridge remains stronger on broad open-ended chat.
- 3.6.0 is not autonomous: a fixed gate and a human decide the release.

## Links

- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.6.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-300m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- PyPI: <https://pypi.org/project/atomzero/3.6.0/>
- 150M tier: <https://huggingface.co/byjameson/atom-zero-150m>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
