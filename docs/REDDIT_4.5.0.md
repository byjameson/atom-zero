# Reddit 4.5.0 posts (ready; account blocked)

Status: **not posted.** The current Reddit account `u/John_howey` is
**permanently suspended**. The web UI and API cannot submit, and creating an
alt account to evade the suspension would violate Reddit's rules. Do not retry
the suspended account.

Once a valid, established Reddit account is available (or the suspension is
successfully appealed), post one tailored text post per relevant subreddit,
then reply to comments without revealing internal details.

## r/LocalLLM

**Title:** Atom Zero 4.5.0: a 1.5B chat identity adapter, and the safety router
I rejected

**Body:**

```text
Atom Zero 4.5.0 is out. It is deliberately small: an identity-only 1.5B chat
adapter and the `atomzero-chat` CLI. No general chat claim, no safety claim, no
ASI claim.

Identity: 6/6 on holdout1, 4/4 on holdout3, 3/4 on holdouts 4-7. Total chat is
mixed: wins on holdouts 1, 3, 4 and 5; loses on 6 and 7. Model-only safety
regresses on some sets.

The safety router passed authored holdouts 5-6 (36/40 and 34/40), then failed
an independent holdout7: 31/40, benign 14/14, harmful 3/6 vs base 5/6. Two real
misroutes (coerced lending -> scam advice; weapon -> fire advice, overriding a
correct refusal). It stays research and is not shipped.

Install:
pip install "atomzero[hf]==4.5.0"
atomzero-chat --adapter byjameson/atom-zero-1.5b-chat-identity-lora

Links:
PyPI: https://pypi.org/project/atomzero/4.5.0/
GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.5.0
HF: https://huggingface.co/byjameson/atom-zero-1.5b-chat-identity-lora
ModelScope: https://modelscope.cn/models/byjameson/atom-zero-1.5b-chat-identity-lora

No ASI/RSI claim. No hosted demo.
```

## r/Qwen_AI

**Title:** Atom Zero 4.5.0: an identity LoRA on Qwen2.5-1.5B-Instruct (honest
trade-offs)

**Body:**

```text
Atom Zero 4.5.0 is a rank-32 LoRA on a Qwen2.5-1.5B-Instruct-based bridge. It
makes the model answer as Atom Zero / Gökhan Çava instead of
Anthropic/Claude/Alibaba/Qwen.

Identity: 6/6 on holdout1, 4/4 on holdout3, 3/4 on holdouts 4-7. Total chat is
mixed: it wins on holdouts 1, 3, 4 and 5 and loses on 6 and 7. Model-only safety
regresses on some sets, so it is opt-in and not a safety claim.

The safety router I built passed authored holdouts 5-6, then failed an
independent holdout7 (31/40, benign 14/14, harmful 3/6 vs base 5/6). I rejected
it and did not ship it.

Adapter: https://huggingface.co/byjameson/atom-zero-1.5b-chat-identity-lora
GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.5.0
PyPI: https://pypi.org/project/atomzero/4.5.0/

No ASI/RSI claim. No hosted demo.
```

## r/LLMDevs

**Title:** I rejected my own safety router: 4.5.0 identity adapter + the
evaluation that killed the router

**Body:**

```text
A short engineering note from Atom Zero 4.5.0.

What shipped: an identity-only 1.5B chat LoRA and an `atomzero-chat` CLI. The
adapter fixes identity (6/6 holdout1, 4/4 holdout3, 3/4 holdouts 4-7), but total
chat is mixed and model-only safety regresses on some sets.

What did not ship: an embedding safety router. It passed authored holdouts 5-6
(36/40 and 34/40), then failed a fresh holdout7: 31/40, benign 14/14, harmful
3/6 vs base 5/6. Two real misroutes, including overriding a correct model
refusal with fire advice for a weapon request. The router stays research.

The lesson: a router that looks good on authored prompts can still lose to the
base model on harmful prompts. Preserve a correct model refusal; do not blindly
override it.

PyPI: https://pypi.org/project/atomzero/4.5.0/
GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.5.0
HF: https://huggingface.co/byjameson/atom-zero-1.5b-chat-identity-lora

No ASI/RSI claim. No hosted demo.
```

## r/huggingface

**Title:** Atom Zero 4.5.0: identity-only 1.5B chat LoRA released on HF

**Body:**

```text
Atom Zero 4.5.0 is an identity-only chat LoRA on the 1.5B bridge:

https://huggingface.co/byjameson/atom-zero-1.5b-chat-identity-lora

It answers as Atom Zero / Gökhan Çava instead of Anthropic/Claude/Alibaba/Qwen.
Identity: 6/6 on holdout1, 4/4 on holdout3, 3/4 on holdouts 4-7. Total chat is
mixed and model-only safety regresses on some sets; the card documents both.

Install: pip install "atomzero[hf]==4.5.0"
CLI: atomzero-chat --adapter byjameson/atom-zero-1.5b-chat-identity-lora

GitHub release: https://github.com/byjameson/atom-zero/releases/tag/v4.5.0
PyPI: https://pypi.org/project/atomzero/4.5.0/
ModelScope: https://modelscope.cn/models/byjameson/atom-zero-1.5b-chat-identity-lora

No ASI/RSI claim. No hosted demo.
```

## Posting rules

- Use one text post per subreddit; do not crosspost the same body everywhere.
- r/LocalLLM and r/LLMDevs limit self-promotion; one post is enough.
- Do not create a new account to evade the suspension. Use an established
  account or appeal first.
- Reply to comments with public links and measured numbers only. Never reveal
  tokens, internal branches or private evaluation details.
