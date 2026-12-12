# Atom Zero 4.9.0 release record

Status: **published** on GitHub, PyPI, Hugging Face and the site; ModelScope
adapter upload was still in progress at the time of this record. This is a
filtered verifier-guided best-of-three instruction pipeline, not a new single
adapter. No ASI/RSI, general-safety or hosted-demo claim.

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
| PyPI | https://pypi.org/project/atomzero/4.9.0/ | JSON + downloaded wheel reports 4.9.0 and contains `verifier_pipeline.py` |
| Hugging Face v14 | https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v14-s13 | adapter SHA-256 matches staged manifest |
| Hugging Face v16 | https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v16-hard-s17 | adapter SHA-256 matches staged manifest |
| ModelScope v14 | https://modelscope.cn/models/byjameson/atom-zero-1.5b-instruction-v14-s13 | adapter SHA-256 matches staged manifest; README updated |
| ModelScope v16 | https://modelscope.cn/models/byjameson/atom-zero-1.5b-instruction-v16-hard-s17 | upload in progress |
| Site | https://byjameson.github.io/atom-zero/ | live page serves 4.9.0 hero, stats and release section |

## Social

- dev.to: https://dev.to/mycute_97b39c4e34027570f9/atom-zero-490-a-verifier-picks-the-best-of-three-local-adapters-3nk0
- X: https://x.com/aigokhan/status/2131616421532623244
- LinkedIn: https://www.linkedin.com/feed/update/urn:li:activity:7537382369398300672/
- Reddit r/LLMDevs: https://www.reddit.com/r/LLMDevs/comments/1yiwame/atom_zero_490_a_verifierguided_bestofthree/
- Reddit r/LocalLLM: https://www.reddit.com/r/LocalLLM/comments/1yiwbsb/atom_zero_490_a_local_verifierguided_bestofthree/
- Medium: skipped while the account is restricted.

## Verification

- Full suite: **2502 passed** (`python -m pytest tests -q`, 309.97s).
- Wheel installs and `atomzero.__version__ == 4.9.0`; `atomzero-verify-chat
  --help` works.
- Adapter SHAs match the staged manifest.
- Both HF adapter cards and the 4.8.0 base card now link to 4.9.0, the live
  demo and the pipeline CLI.
- GitHub profile bio updated to 4.9.0.

## Safety boundary

The raw adapters are unsafe without the filter. The pipeline parses exact
format rules, not safety intent; chat/safety prompts fall back to 4.8.0. No
general-safety guarantee.

## Resources

Free Kaggle T4 only for prior training; local RTX 3050 for the holdout45
evals; Vast credit **$0.32**, no instance; AWS probe automation paused, no AWS
instances or volumes.
