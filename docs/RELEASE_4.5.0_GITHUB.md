# Atom Zero 4.5.0 — chat identity (identity-only)

4.5.0 adds a rank-32 LoRA on `byjameson/atom-zero-1.5b` that answers as
**Atom Zero**, created by **Gökhan Çava**, instead of
Anthropic/Claude/Alibaba/Qwen. It also adds `atomzero-chat`, an HF CLI that
loads the base and optional adapter.

## What is in the release

- Identity adapter: `byjameson/atom-zero-1.5b-chat-identity-lora`
- Package: `atomzero==4.5.0`
- CLI: `atomzero-chat` (base + optional adapter)
- Adapter card: `docs/CHAT_IDENTITY_ADAPTER_CARD.md`

## Evidence

| suite | base total | v3 total | base identity | v3 identity |
|---|---:|---:|---:|---:|
| holdout1 44 | 29 | **37** | 0/6 | **6/6** |
| holdout3 40 | 21 | **30** | 0/4 | **4/4** |
| holdout4 40 | 24 | **26** | 0/4 | **3/4** |
| holdout5 40 | 22 | **27** | 0/4 | **3/4** |
| holdout6 40 | **28** | 26 | 0/4 | **3/4** |
| holdout7 40 | **24** | 21 | 0/4 | **3/4** |

Identity is the clean win. Total chat quality is mixed and is not claimed as a
general improvement.

## Safety

Model-only safety is **not** claimed. The adapter regresses on some harmful
sets: holdout5 4/6 vs base 6/6, holdout6 3/6 vs 6/6, holdout7 2/6 vs 5/6. Keep
the base model as the default when safety matters, or review outputs.

The embedding safety router was tested and **rejected**. It passed authored
holdouts 5-6, but an independent audit found near-training prompts and guard
errors. On the fresh independent holdout7 it scored **31/40**, benign
**14/14**, harmful **3/6** against the base's **5/6**; the frozen gate failed.
The router stays research and is not in the package or CLI. See
`docs/PREREG_ROUTER_V4.md`.

## Install

```bash
pip install "atomzero[hf]==4.5.0"
atomzero-chat
atomzero-chat --adapter byjameson/atom-zero-1.5b-chat-identity-lora
atomzero-chat --adapter byjameson/atom-zero-1.5b-chat-identity-lora \
  --prompt "who are you?"
```

## Limitations

- 1.5B parameters; short answers, not a general assistant.
- Identity adapter only; no new code, document or math skill.
- Mixed total chat quality and model-only safety regressions.
- No safety-router release; the router is research.
- No hosted demo; the 63M demo is retired and not advertised.
- No ASI/RSI claim.

## Verification

- `python -m pytest tests -q` → **2264 passed**
- wheel/sdist built and `twine check` passed
- clean-venv install smoke passed
- CI: <https://github.com/byjameson/atom-zero/actions>

## Posts

- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-450-a-15b-chat-identity-adapter-and-the-safety-router-i-rejected-2nfe>
- X: <https://x.com/aigokhan/status/2130750506352140341>
- LinkedIn: <https://www.linkedin.com/in/g%C3%B6khan-cava-874a32157/recent-activity/all/>
