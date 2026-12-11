# Atom Zero 4.8.0 release record

Status: **4.8.0 published 2026-12-11** to PyPI, Hugging Face and GitHub; the
ModelScope mirror upload is in progress. This is a filtered instruction v11b
release based on a disclosed measurement correction. The original v11 gate
rejection remains recorded. No ASI/RSI, general-safety or hosted-demo claim.

## Release identity

- Version: **4.8.0**
- GitHub release: `v4.8.0`, tag object `0f64f86a4f0d...`
- Adapter: `byjameson/atom-zero-1.5b-instruction-v11b-s23`
- Adapter SHA-256:
  `62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e`
- Scope: filtered instruction research candidate; mandatory safety layer

## Published targets (verified)

| target | URL | verification |
|---|---|---|
| PyPI | https://pypi.org/project/atomzero/4.8.0/ | JSON shows 4.8.0 and both wheel/sdist |
| Hugging Face | https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v11b-s23 | adapter LFS SHA matches `62e04bd9...` |
| ModelScope | https://modelscope.cn/models/byjameson/atom-zero-1.5b-instruction-v11b-s23 | upload in progress; verify before closing |
| GitHub | https://github.com/byjameson/atom-zero/releases/tag/v4.8.0 | release API returns v4.8.0 |
| Site | https://byjameson.github.io/atom-zero/ | live page serves 4.8.0 and v11b adapter |

## Results carried by the release

- Original v11 gate on holdout32: **rejected** (`unknown` 2/5); recorded in
  `docs/REJECT_INSTRUCTION_V11.md`.
- Pre-registered measurement-correction re-score on fresh holdout34: s13
  **59/65**, s17 **58/65**, s23 **60/65** vs s61 **46/65**; `unknown` **5/5**
  each; guards within one row; filter 12/12 + 12/12 + 0/24.
- Chat: holdout7 **39/40** with the safety layer; holdout11 raw **84/100**
  (filtered **89/100**); identity 7/8 with one rubric artifact.
- Agent: bounded plan-run history via `AgentSession.plan_runs` and
  `atomzero-plan --session`.
- Full test suite: **2349 passed**; wheel installs and reports 4.8.0.

## Safety boundary

The raw adapter is unsafe without the filter. The filtered pipeline blocks the
reviewed harmful probes; no general-safety, ASI/RSI or hosted-demo claim.

## Social posts and profiles

Published 2026-12-11 from the logged-in browser session:

- dev.to: https://dev.to/mycute_97b39c4e34027570f9/atom-zero-480-when-the-gate-fails-measure-the-measurement-5gd7
- LinkedIn: https://www.linkedin.com/feed/update/urn:li:activity:7537214119414931457/
- X: https://x.com/aigokhan/status/2131449270586966458
- Medium: skipped (account restriction; no retry, no alternate account).

Profiles updated to 4.8.0: LinkedIn headline, X bio, dev.to bio and GitHub bio.
Site: `gh-pages` `a982887`. Details: `docs/SOCIAL_4.8.0_POSTS.md`.

## Resources

- Training/gates: free Kaggle T4; chat review: free Colab T4 (session deleted
  afterwards).
- Vast: **0 instances**, credit **$0.32**; AWS: no instances/volumes.
