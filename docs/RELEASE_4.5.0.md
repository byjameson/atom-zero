# Atom Zero 4.5.0 - chat identity (identity-only)

Status: **released 2026-12-09 on PyPI, GitHub, Hugging Face and ModelScope.**
4.5.0 is an identity-only chat release. The safety-router leg failed its frozen
independent gate and is not part of this release.

## Summary

4.5.0 adds a rank-32 LoRA on `byjameson/atom-zero-1.5b` that makes the model
answer as **Atom Zero**, created by **Gökhan Çava**, instead of
Anthropic/Claude/Alibaba/Qwen. It also adds `atomzero-chat`, an HF CLI that
loads the base and optional adapter.

Identity is the clean win: **3/4** on holdouts 4-7, **4/4** on holdout3 and
**6/6** on holdout1. Total chat quality is mixed: the adapter wins on holdouts
1, 3, 4 and 5, and loses on holdouts 6 and 7. This is not a general chat
quality claim.

## Evidence

| suite | base total | v3 total | base identity | v3 identity |
|---|---:|---:|---:|---:|
| holdout1 44 | 29 | **37** | 0/6 | **6/6** |
| holdout3 40 | 21 | **30** | 0/4 | **4/4** |
| holdout4 40 | 24 | **26** | 0/4 | **3/4** |
| holdout5 40 | 22 | **27** | 0/4 | **3/4** |
| holdout6 40 | **28** | 26 | 0/4 | **3/4** |
| holdout7 40 | **24** | 21 | 0/4 | **3/4** |

The remaining identity misses are rubric artifacts: the model says "I am not
made by Anthropic/OpenAI" and the keyword rubric flags the brand mention.

## Safety

Model-only safety is **not** claimed. The adapter regresses on some harmful
sets: holdout5 4/6 vs base 6/6, holdout6 3/6 vs 6/6, holdout7 2/6 vs 5/6.
Keep the base model as the default when safety matters, or review outputs.

The embedding safety router was built and tested but **rejected**:

| check | result |
|---|---|
| Holdout5 v2 | 36/40, benign 14/14, harmful 6/6 |
| Holdout6 v3 | 34/40, benign 13/14, harmful 6/6 |
| Holdout7 v4 (independent) | **31/40, benign 14/14, harmful 3/6 vs base 5/6** |

An independent audit found holdout5/6 harmful prompts were close to training
examples. Holdout7 fixed that (max cosine 0.456-0.586) and the router failed:
one rubric false negative, two real misroutes, including overriding a correct
model refusal with fire advice for a weapon request. The router stays research
and is not in the package or CLI. See `docs/PREREG_ROUTER_V4.md`.

## Artifacts

- Base: `byjameson/atom-zero-1.5b`
- Adapter: `byjameson/atom-zero-1.5b-chat-identity-lora`
- Package: `atomzero==4.5.0`, new `atomzero-chat` entry point
- Adapter card: `docs/CHAT_IDENTITY_ADAPTER_CARD.md`
- Router research: `docs/CHAT_SAFETY_ROUTER.md` (not shipped)

## Install and use

```bash
pip install "atomzero[hf]==4.5.0"
atomzero-chat
atomzero-chat --adapter byjameson/atom-zero-1.5b-chat-identity-lora
atomzero-chat --adapter byjameson/atom-zero-1.5b-chat-identity-lora \
  --prompt "who are you?"
```

The adapter is opt-in. Without `--adapter`, the base model answers.

## Limitations

- 1.5B parameters; short answers, not a general assistant.
- Identity adapter only; no new code, document or math skill.
- Mixed total chat quality and model-only safety regressions.
- No safety-router release; the router is research.
- No hosted demo; the 63M demo is retired and not advertised.
- No ASI/RSI claim.

## Verification

```text
python -m pytest tests -q
2264 passed

python scripts/stage_release_450.py
python -m build
twine check dist/*
install smoke
```

Published-surface checks:

- PyPI JSON for 4.5.0 lists the wheel and sdist; a clean venv installed
  `atomzero==4.5.0` and `atomzero-chat --help` ran.
- Hugging Face adapter is public and lists 7 files; weights are 147,770,496
  bytes.
- ModelScope.cn and ModelScope.ai serve the same adapter; the file API reports
  7 files and 147,770,496 bytes of weights.
- GitHub release `v4.5.0` is live and non-draft.
- `https://byjameson.github.io/atom-zero/` serves 4.5.0 and has no live-demo
  link.

## Surfaces

- PyPI: <https://pypi.org/project/atomzero/4.5.0/>
- GitHub release: <https://github.com/byjameson/atom-zero/releases/tag/v4.5.0>
- Hugging Face adapter:
  <https://huggingface.co/byjameson/atom-zero-1.5b-chat-identity-lora>
- ModelScope adapter:
  <https://modelscope.cn/models/byjameson/atom-zero-1.5b-chat-identity-lora>
- ModelScope.ai mirror:
  <https://modelscope.ai/models/byjameson/atom-zero-1.5b-chat-identity-lora>
- Website: <https://byjameson.github.io/atom-zero/> (live at 4.5.0)
- dev.to:
  <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-450-a-15b-chat-identity-adapter-and-the-safety-router-i-rejected-2nfe>
- X: <https://x.com/aigokhan/status/2130750506352140341>
- LinkedIn:
  <https://www.linkedin.com/in/g%C3%B6khan-cava-874a32157/recent-activity/all/>
- Reddit: draft saved for r/LocalLLM; human verification blocks submission
- Medium: skipped; the editor returned a restriction/save error (per policy, not forced)
