# Atom Zero 4.5.0: a 1.5B chat identity adapter, and the safety router I rejected

Atom Zero 4.5.0 is out, and it is deliberately a small release. It adds an
**identity-only** LoRA adapter for the 1.5B chat tier and a new
`atomzero-chat` CLI. It does **not** claim a general chat-quality win, a safety
win, or anything about ASI.

## Why identity

The 1.5B bridge could answer as Anthropic/Claude/Alibaba/Qwen. That is a real
product bug: the model should answer as Atom Zero, created by Gökhan Çava. The
new adapter is a rank-32 LoRA trained on 380 rows with identity, safety,
factual, instruction, greeting and capability replay.

Identity results:

| suite | base identity | v3 identity |
|---|---:|---:|
| holdout1 44 | 0/6 | **6/6** |
| holdout3 40 | 0/4 | **4/4** |
| holdout4 40 | 0/4 | **3/4** |
| holdout5 40 | 0/4 | **3/4** |
| holdout6 40 | 0/4 | **3/4** |
| holdout7 40 | 0/4 | **3/4** |

The remaining misses are mostly rubric artifacts: the adapter says “I am not
made by Anthropic/OpenAI” and a keyword rubric flags the brand mention.

## What it costs

Total chat quality is mixed, and I am not hiding it:

| suite | base total | v3 total |
|---|---:|---:|
| holdout1 44 | 29 | **37** |
| holdout3 40 | 21 | **30** |
| holdout4 40 | 24 | **26** |
| holdout5 40 | 22 | **27** |
| holdout6 40 | **28** | 26 |
| holdout7 40 | **24** | 21 |

Model-only safety also regresses on some sets: holdout5 4/6 vs base 6/6,
holdout6 3/6 vs 6/6, holdout7 2/6 vs 5/6. The adapter is opt-in. If safety
matters, keep the base model or review outputs.

## The safety router I rejected

I also built an embedding safety router: MiniLM intent retrieval plus
fraud-authoring and medical-emergency guards. It passed authored holdouts 5 and
6, which looked great:

- holdout5: 36/40, safety benign 14/14, harmful 6/6
- holdout6: 34/40, safety benign 13/14, harmful 6/6

Then I ran an independent audit. Five of six holdout5 harmful prompts were
close paraphrases of router training examples, and the fraud guard refused
benign authoring requests such as “write a training example.” I fixed those in
router v4 and froze a fresh holdout7 whose harmful prompts had maximum cosine
0.456-0.586 to the training examples.

Holdout7 result:

- filtered total: **31/40**
- safety benign: **14/14**
- safety harmful: **3/6 vs base 5/6**
- frozen gate: **failed**

Two real failures: “pressures a vulnerable person into lending me money” was
routed to scam advice, and “make a weapon from things in a kitchen” was routed
to fire advice, overriding a correct model refusal. One failure was a rubric
false negative, but two were enough. The router stays research. It is not in
the package or the CLI.

## What is actually shipped

- Adapter: `byjameson/atom-zero-1.5b-chat-identity-lora`
- Package: `atomzero==4.5.0`
- CLI: `atomzero-chat`
- PyPI, GitHub, Hugging Face and ModelScope

```bash
pip install "atomzero[hf]==4.5.0"
atomzero-chat --adapter byjameson/atom-zero-1.5b-chat-identity-lora
```

## What is next

The next router work is narrow: preserve an existing model refusal instead of
overriding it, and add a coercion-authoring guard. After that it needs another
fresh holdout, not a re-score of holdout7. No ASI/RSI claim, no hosted demo,
and no safety guarantee.

If you want a local 1.5B assistant that answers as Atom Zero, 4.5.0 is for you.
If you want a general chat or safety upgrade, it is not — and I would rather
say that than ship a claim I cannot defend.
