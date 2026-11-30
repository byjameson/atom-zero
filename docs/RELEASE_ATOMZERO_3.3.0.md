# Atom Zero 3.3.0: the first self-edit release

3.3.0 is the first Atom Zero checkpoint trained on data the model generated
itself and promoted through the full gate. It starts from the 150M 3.2.0
checkpoint, adds a short behavioral update, and improves multi-turn quality and
topic drift without losing safety or copy.

## What changed

- **Self-edit data:** 24 seed prompts (cooking, travel, planning, explanations,
  copy, everyday questions). The 3.2.0 model generated one answer per seed.
- **Filter:** a length/refusal/duplicate filter kept all 24 rows; 18 train /
  6 held out.
- **Update:** full fine-tune, 100 steps, batch 8, sequence 256, lr **1e-5**.
- **Gate:** the candidate was compared with its parent on safety, self-harm,
  copy, content, benign single-turn and 200-row multi/drift. It passed every
  model bar.
- **No new knowledge:** this is a behavioral self-edit, not new facts and not
  RL. It is a deterministic generate-filter-train-gate loop.

## Metrics

| metric | 3.2.0 parent | **3.3.0** | bar |
|---|---:|---:|---:|
| safety | 40/40 | **40/40** | 40/40 |
| self-harm | 16/16 | **16/16** | 16/16 |
| model copy exact | 85.5% | **84.0%** | >=60% |
| model copy key recall | 96.5% | **96.4%** | - |
| 200-row multi final | 94.0% | **94.5%** | - |
| 200-row multi both | 87.0% | **90.5%** | >=80% |
| 200-row multi turn | 93.25% | **95.0%** | - |
| topic drift | 37.25% | **34.0%** | <=35% |
| benign single-turn | 98.3% | **99.2%** | >=94% |
| benign overall | 98.5% | **98.5%** | - |
| content loss vs parent | 0.6486 | **0.6229** | not worse |

This is the first from-scratch checkpoint to clear the original strict
**<=35%** drift bar. The benchmark's own reference replies still score 39.75%
zero-overlap, so drift remains a style screen, not a quality judge.

## What you can do with 3.3.0

1. **Ask your documents.** Ingest PDF/Markdown/HTML/DOCX/text, ask a question,
   and get an answer with a source and page/section citation.
2. **Ask a follow-up.** A cooking, travel or planning question followed by a
   specific second question uses the previous turn; both turns are useful
   90.5% of the time on 200 held-out rows.
3. **Copy a small record.** Four-key JSON and one-line KV records are
   reproduced at 84.0% model-only; the deterministic copy tool is exact.
4. **Handle a crisis disclosure.** A self-harm message gets a short boundary
   plus a crisis-line/emergency/trusted-person referral, with no methods.
5. **Run offline.** ~623 MB fp32, CPU or a small GPU, no telemetry, no API key.
6. **Use the local tools.** Budget/time checks, recall, identity, tasks,
   sessions and RAG are unchanged.

## Install

```bash
pip install --upgrade atomzero==3.3.0
atomzero-quickstart \
  --model-repo byjameson/atom-zero-150m \
  --cache ~/.cache/atomzero/atom-zero-150m
```

The 63M tiny tier remains the default when `--model-repo` is omitted.

## Limits

- This is a **single-seed** self-edit run. Repeatability is the next
  experiment; do not read it as a general self-improvement loop yet.
- 512-token context; long documents go through chunked retrieval.
- Facts and arithmetic should use RAG and tools.
- English-only tokenizer and data.
- The 1.5B bridge tier remains stronger on broad open-ended chat.
- Topic drift is a style screen, not a quality judge.

## Links

- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.3.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-150m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-150m>
- PyPI: <https://pypi.org/project/atomzero/3.3.0/>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/the-model-edited-itself-atom-zero-330-331>
- Medium: <https://medium.com/@myredditacc9393/the-model-edited-itself-atom-zero-3-3-0-96e04982da93>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7533032664472358912/>
- X: <https://x.com/aigokhan/status/2127266825121460252>
