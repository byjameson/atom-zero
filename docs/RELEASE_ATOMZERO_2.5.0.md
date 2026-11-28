# Atom Zero 2.5.0 — exact number-only answers and enforced reply shape

2.5.0 is a runtime release. The weights stay at **1.4.0** (the 2.4.0
checkpoint), so the 2.4.0 chat profile carries over unchanged. What changes is
a small deterministic layer between the model and the user.

## What changed

- **Number only.** When the user asks for a number-only answer to a single
  `a op b` arithmetic question (`times`, `x`, `plus`, `minus`, `divided by`),
  the runtime computes it exactly and returns the bare integer.
- **One sentence.** A request for one sentence is cut at the first sentence
  boundary and capped at 35 words.
- **Required opener.** “Start with ‘Sure’”, “begin with ‘Sure’” or “say ‘Sure’
  first” is enforced if the model did not already comply.
- Refusals and safety-filtered replies are never reformatted. The layer changes
  shape, not content quality.

## Metrics

| surface | result |
|---|---|
| held-out format set, model only | 14/70 (20.0%) |
| held-out format set, product path | **35/70 (50.0%)** |
| one-sentence | 10/10 |
| number-only | 10/10 |
| required opener | 7/10 |
| bullet lists / JSON keys / uncertainty | 0/10 (model-limited) |
| 2.4.0 weights: single-turn | 98.2% (107/109 clean; 97.5% on 120) |
| 2.4.0 weights: 200-row multi | 91.0 / 83.0 |
| 2.4.0 weights: 4-key copy | 62.5% |
| safety / self-harm | 40/40 / 16/16 |
| routed context | 100% (200/200) |

## What you can do with 2.5.0

1. **Get an exact arithmetic result.** “What is 17 times 3? Reply with the
   number only.” -> **51**.
2. **Ask for one sentence.** “Explain what a fuse does in one sentence.” ->
   exactly one sentence, at most 35 words.
3. **Require an opening word.** “Start your reply with ‘Sure’ and suggest a
   name for a kayak.” -> the reply begins with “Sure”.
4. **Ask who it is.** “Who are you?” -> “I am Atom Zero, a local assistant
   created by Gökhan Çava.”
5. **Recall facts, check budgets/time, copy records, ask cited document
   questions, and run offline** with the same tool set as 2.4.0.

## Limits

- The layer enforces shape; it does not improve the model's content. Ask a
  question the model cannot answer and the answer stays weak.
- Arithmetic is limited to a single operation in a prompt that explicitly asks
  for a number only. Multi-step expressions stay with the model.
- Bullet lists, JSON with invented keys and “say so if you don't know” remain
  model-limited; JSON/KV records with supplied data are covered by the exact
  copy tool.
- ModelScope mirrors the weights as `model.pt.partNN` plus `join_parts.py`
  because its per-connection upload is slow; the package itself downloads from
  Hugging Face.

## Install

```bash
pip install --upgrade atomzero==2.5.0
atomzero quickstart
```

## Links

- PyPI: <https://pypi.org/project/atomzero/2.5.0/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v2.5.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-63m-balanced>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-63m-balanced>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
- 2.4.0 note: <https://github.com/byjameson/atom-zero/blob/main/docs/RELEASE_ATOMZERO_2.4.0.md>
