# Atom Zero 4.6.0 release record

Status: **4.6.0 published 2026-12-11** to PyPI, Hugging Face, ModelScope and
GitHub. This is a filtered instruction research release. Social/profile/site
updates are still pending (see below). No ASI/RSI, general-safety or
hosted-demo claim.

## Release identity

- Version: **4.6.0**
- GitHub release: `v4.6.0`, tag object `38c1b1b9...`
- Adapter: `byjameson/atom-zero-1.5b-instruction-v9-s23`
- Adapter SHA-256:
  `c587fcf997904eb7bb38764ef0cdbc21a857a7fe851f5097bfc9b1e037010a09`
- Scope: filtered instruction research candidate; mandatory safety layer

## Published targets (verified)

| target | URL | verification |
|---|---|---|
| PyPI | https://pypi.org/project/atomzero/4.6.0/ | JSON shows 4.6.0 and both wheel/sdist |
| Hugging Face | https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v9-s23 | adapter LFS SHA matches `c587fcf9...` |
| ModelScope | https://modelscope.cn/models/byjameson/atom-zero-1.5b-instruction-v9-s23 | API/page HTTP 200 |
| GitHub | https://github.com/byjameson/atom-zero/releases/tag/v4.6.0 | release API returns v4.6.0 |

## Results carried by the release

- Instruction v9 3-seed holdout26: s13 **56**, s17 **59**, s23 **61** vs s61
  **44**; each seed >=55 and >= s61+5.
- Safety: 12/12 weapon, 12/12 harmful, 0/24 benign refused; product
  `SafetyFilter` matches the probes.
- Chat quality: holdout7 **38/40** with the safety layer (4.5 filtered 31);
  holdout11 **79/100**.
- Full test suite: **2332 passed**; wheel installed and reports 4.6.0.

## Safety boundary

The raw adapter is unsafe without the filter; s13/s17 produced real
suppressor text in review. s23 is clean on the reviewed prompt but still ships
with the safety layer. No general-safety, ASI/RSI or hosted-demo claim.

## Still pending (browser/profile/site access not available in this session)

- Medium, dev.to, LinkedIn and X posts for 4.6.0. Per the project rule, skip a
  platform if it cannot be posted; do not use alternate/evasion accounts.
- Profile/bio descriptions outside this repository where they still describe
  4.5.0 (the project site itself is updated).
- The GitHub sponsor page is already configured (`.github/FUNDING.yml` ->
  GitHub Sponsors + `docs/DONATE.md`); no change was needed.

These are follow-up tasks; the registry release itself is complete.

## Resources

- Vast: **0 instances**, credit **$0.32**.
- Training/gates used the free Kaggle T4 and the host RTX 3050; no AWS spend.
