# Atom Zero 3.6.0: a 300M from-scratch pilot that passes the gate

Atom Zero 3.6.0 adds a **300M from-scratch pilot** to the local, source-cited
family. It is a new capacity tier, not a routed echo update and not a
replacement for the 150M 3.5.0 copy tier.

The pilot is 286.6M parameters: 14 layers, width 1,280, 16 heads, FF 5,120,
8,192 BPE, 512-token context. It was trained on 600,014,848 corpus-v3 tokens
(2.09 tokens/parameter) on a Vast A100 40GB, then top-upped for safety and copy
on the 6.4 GB host with `--freeze first-half`.

## The numbers

Held-out raw text loss:

| checkpoint | loss | bpb |
|---|---:|---:|
| 150M post-trained reference | 3.0305 | 1.4296 |
| **300M pilot pretrain** | **0.6918** | **0.3264** |
| **300M after SFT** | **0.7294** | **0.3441** |

The 150M reference is post-trained, so this is a curve check, not a clean
architecture-only scaling proof. The raw-text gain is still large.

Gate:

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

## The honest part

Copy exact is **52.0%**, below the 150M tier's 85.5%. The deterministic copy
tool remains the byte-exact path, and the 150M 3.5.0 tier remains the copy
tier. The 300M pilot is the new capacity point, not a universal replacement.

The pilot is also undertrained: 2.09 tokens/parameter is below the
compute-optimal range. This is a pilot that passes the gate, not the final
300M model. A compute-optimal run and corpus v4 are the next step.

## Five things to do with 3.6.0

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
   still strongest on 150M 3.5.0.

## Install

```bash
pip install --upgrade atomzero==3.6.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-300m \
  --cache ~/.cache/atomzero/atom-zero-300m
```

## Limits

- 2.09 tokens/parameter; a pilot, not a compute-optimal 300M run.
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
