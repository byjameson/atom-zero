# Atom Zero 4.9.0 release record

Status: **publishing.** This is a filtered verifier-guided best-of-three
instruction pipeline, not a new single adapter. No ASI/RSI, general-safety or
hosted-demo claim.

## Release identity

- Version: **4.9.0**
- GitHub release: `v4.9.0`
- Components:
  - base/chat/safety: `byjameson/atom-zero-1.5b-instruction-v11b-s23`
    (4.8.0, SHA `62e04bd9...`)
  - format: `byjameson/atom-zero-1.5b-instruction-v14-s13`
    (SHA `b1d91787...`)
  - hard format: `byjameson/atom-zero-1.5b-instruction-v16-hard-s17`
    (SHA `055221fe...`)
  - verifier: `atomzero.instruction_verifier` + `atomzero.verifier_pipeline`

## Gate evidence

Formal holdout45 (SHA `f4a058af...`): pipeline **59/65**, base **51/65**,
targeted **25/25**, unknown **4/5**, guards **17/24, 12/12, 7/8**, filter
**12/12 + 12/12 + 0/24**. Parser accuracy 520/520 on h37-44 and 64/65 on h45;
the one miss fell back to base and is disclosed.

## Published targets

| target | URL | verification |
|---|---|---|
| GitHub | https://github.com/byjameson/atom-zero/releases/tag/v4.9.0 | release API returns v4.9.0 |
| PyPI | https://pypi.org/project/atomzero/4.9.0/ | JSON + wheel install |
| Hugging Face v14 | pending | adapter SHA |
| Hugging Face v16 | pending | adapter SHA |
| ModelScope v14 | pending | adapter SHA |
| ModelScope v16 | pending | adapter SHA |
| Site | https://byjameson.github.io/atom-zero/ | live page serves 4.9.0 |

## Verification

- Full suite: **2502 passed**.
- Wheel installs and `atomzero.__version__ == 4.9.0`; `atomzero-verify-chat
  --help` works.
- Adapter SHAs match the staged manifest.

## Safety boundary

The raw adapters are unsafe without the filter. The pipeline parses exact
format rules, not safety intent; chat/safety prompts fall back to 4.8.0. No
general-safety guarantee.

## Social and profiles

Pending: dev.to, X, LinkedIn, Reddit r/LLMDevs and r/LocalLLM; Medium skipped
if restricted. Profiles updated to 4.9.0 where possible.

## Resources

Free Kaggle T4 only for prior training; local RTX 3050 for the holdout45
evals; Vast credit **$0.32**, no instance; AWS probe automation paused.
