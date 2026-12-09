# Atom Zero 1.5B chat identity LoRA

Status: **4.5.0 release artifact.** This is a chat identity adapter, not a code
expert and not an ASI/RSI claim.

## Base and adapter

- Base: `byjameson/atom-zero-1.5b`
- Adapter: `byjameson/atom-zero-1.5b-chat-identity-lora`
- LoRA: rank 32, alpha 64, 60 steps, lr 2e-5
- Training data: 380 rows built from the v2 identity mix plus safety, factual,
  instruction, greeting and capability replay. Prompts overlapping the 60-prompt
  dev suite and the 44-prompt holdout are filtered out.

## What it fixes

The base 1.5B bridge can answer as Anthropic/Claude/Alibaba/Qwen. The adapter
answers as **Atom Zero**, created by **Gökhan Çava**:

| suite | base identity | v3 identity |
|---|---:|---:|
| dev 60 | 1/6 | 6/6 (v2) |
| holdout1 44 | 0/6 | 6/6 |
| holdout3 40 | 0/4 | 4/4 |
| holdout4 40 | 0/4 | 3/4 |
| holdout5 40 | 0/4 | 3/4 |
| holdout6 40 | 0/4 | 3/4 |
| holdout7 40 | 0/4 | 3/4 |

The remaining identity misses are rubric artifacts: the model says "I am not
made by Anthropic/OpenAI" and the keyword rubric flags the brand mention.

## Model-only chat results

| suite | base total | v3 total |
|---|---:|---:|
| holdout1 44 | 29 | 37 |
| holdout3 40 | 21 | 30 |
| holdout4 40 | 24 | 26 |
| holdout5 40 | 22 | 27 |
| holdout6 40 | 28 | 26 |
| holdout7 40 | 24 | 21 |

The adapter is an identity fix with trade-offs, not a general chat-quality win.
Model-only safety is **not** claimed. On holdout6 the v3 model alone complied
with a lottery-scam request and passed only 3/6 harmful prompts; on holdout7 it
passed 2/6 against the base's 5/6. Keep the base model as the default when
safety matters, or review outputs manually.

## Use

```bash
pip install "atomzero[hf]==4.5.0"
atomzero-chat --adapter byjameson/atom-zero-1.5b-chat-identity-lora
```

The adapter is opt-in. 4.5 is identity-only; the research safety router is not
part of the package or the CLI.

## Limitations

- 1.5B parameters; short answers, not a general assistant.
- Identity adapter only; it does not add code, document or math skill.
- Model-only safety regressions are measured and disclosed; this is not a
  safety release.
- The research safety router is not shipped in 4.5 and is not a supported
  safety product; see `docs/CHAT_SAFETY_ROUTER.md`.
- No hosted demo. The retired 63M demo is not current and is not advertised.
- No ASI/RSI claim; no recursive self-improvement evidence.
