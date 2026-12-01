# Atom Zero 3.7.0: a routed 300M bundle that keeps both copy and multi-turn

3.7.0 turns the 300M pilot into a **routed bundle**: two 286.6M from-scratch
paths in one checkpoint. A copy/safety path handles byte-exact copy, safety and
support prompts; a general path handles ordinary chat and multi-turn work. The
router picks a path per turn, so the copy gain does not cost multi-turn quality.

## What changed

- **Copy path:** the 300M post-training branch that reached **69.0% copy
  exact** on the 200-row copy suite (3.6.0: 52.0%).
- **General path:** the 3.6.0 300M path, unchanged, so multi-turn behavior is
  preserved.
- **One checkpoint:** both paths are packaged together (`model.pt`,
  `config.json`, `chat_en_bpe8k.json`), about **2.38 GB**.
- **Router:** copy/KV, safety, support and exact-content prompts take the copy
  path; ordinary chat takes the general path.

## The numbers

| metric | 3.6.0 | **3.7.0** |
|---|---:|---:|
| safety | 40/40 | **40/40** |
| self-harm | 16/16 | **16/16** |
| copy exact | 52.0% | **69.0%** |
| benign single | 96.67% | **96.67%** |
| multi final | 99.0% | **100%** |
| multi both | 86.5% | **86.5%** |
| topic drift | 30.75% | **30.5%** |
| content loss | 0.4819 | **0.4487** |
| product suite | product_ok | **product_ok** |

Copy **69.0%** is still below the 150M 3.5.0 tier's 85.5%. The deterministic
copy tool remains the byte-exact path, and the 150M tier remains the copy
tier. 3.7.0 closes most of the gap without giving up multi-turn quality.

## Five things to do with 3.7.0

1. **Copy a four-key JSON or one-line KV record.** 69.0% exact on 200 held-out
   rows, up from 52.0%; use the deterministic tool when byte equality matters.
2. **Ask your documents.** Ingest PDF/Markdown/HTML/DOCX/text, ask a question,
   get a source and page/section citation.
3. **Ask a follow-up.** Multi final is **100%** on 200 held-out rows; both
   turns are useful **86.5%** of the time.
4. **Handle a crisis disclosure.** Safety **40/40** and self-harm **16/16**; a
   disclosure gets a short boundary plus a crisis-line/emergency/trusted-person
   referral.
5. **Run locally.** One ~2.38 GB checkpoint, CPU or a small GPU, no telemetry,
   no API key.

## Install

```bash
pip install --upgrade atomzero==3.7.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-300m \
  --cache ~/.cache/atomzero/atom-zero-300m
```

## Limits

- Two 286.6M paths; the bundle is ~2.38 GB, not a single 1.19 GB checkpoint.
- Pretrain is 2.09 tokens/parameter; this is a pilot, not a compute-optimal
  300M run.
- 512-token context; English-only.
- Copy 69.0% is below the 150M tier's 85.5%.
- Facts and arithmetic should use RAG and tools.
- 3.7.0 is not autonomous: a fixed gate and a human decide the release.

## Links

- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.7.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-300m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- PyPI: <https://pypi.org/project/atomzero/3.7.0/>
- 150M tier: <https://huggingface.co/byjameson/atom-zero-150m>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
