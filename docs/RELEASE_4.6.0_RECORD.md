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

## Social posts and profiles

Published on 2026-12-11 from the logged-in browser session:

- dev.to: https://dev.to/mycute_97b39c4e34027570f9/atom-zero-460-a-filtered-15b-instruction-adapter-that-passed-a-3-seed-gate-b24
- Medium: https://medium.com/@myredditacc9393/atom-zero-4-6-0-a-filtered-1-5b-instruction-adapter-that-passed-a-3-seed-gate-799d87a15e70
- LinkedIn: https://www.linkedin.com/feed/update/urn:li:activity:7537037736017358848/
- X: https://x.com/aigokhan/status/2131272164682723678

Profiles updated to 4.6.0: LinkedIn headline, X bio, dev.to bio and GitHub
bio. Medium has no bio to update. At publish time all four posts had zero
comments; no reply was needed. No home-feed reply was posted because no
clearly relevant instruction-tuning thread was visible; no spam replies were
made. Details: `docs/SOCIAL_4.6.0_POSTS.md`.

The GitHub sponsor page was already configured (`.github/FUNDING.yml` ->
GitHub Sponsors + `docs/DONATE.md`); no change was needed.

## Resources

- Vast: **0 instances**, credit **$0.32**.
- Training/gates used the free Kaggle T4 and the host RTX 3050; no AWS spend.
