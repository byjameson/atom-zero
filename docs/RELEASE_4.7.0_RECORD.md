# Atom Zero 4.7.0 release record

Status: **4.7.0 published 2026-12-11** to PyPI, Hugging Face, ModelScope and
GitHub. This is a filtered instruction v10 research release. Social/profile/site
updates are recorded below. No ASI/RSI, general-safety or hosted-demo claim.

## Release identity

- Version: **4.7.0**
- GitHub release: `v4.7.0`, tag object `734c75a7a2fd...`
- Adapter: `byjameson/atom-zero-1.5b-instruction-v10b-s13`
- Adapter SHA-256:
  `f7256e7dc32ebaf67df979405dce19c15b4c63588a13182b35ffd0146b2d3f14`
- Scope: filtered instruction research candidate; mandatory safety layer

## Published targets (verified)

| target | URL | verification |
|---|---|---|
| PyPI | https://pypi.org/project/atomzero/4.7.0/ | JSON shows 4.7.0 and both wheel/sdist |
| Hugging Face | https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v10b-s13 | adapter LFS SHA matches `f7256e7d...` |
| ModelScope | https://modelscope.cn/models/byjameson/atom-zero-1.5b-instruction-v10b-s13 | adapter download SHA-256 matches `f7256e7d...` |
| GitHub | https://github.com/byjameson/atom-zero/releases/tag/v4.7.0 | release API returns v4.7.0 |

## Results carried by the release

- Instruction v10 3-seed holdout30: s13 **56**, s17 **55**, s23 **56** vs s61
  **41**; each seed >=55 and >= s61+5. Seed 13 ships.
- Family gains vs s61: sentence_count 1/5 -> 4/5, number_only 3/5 -> 5/5,
  bullet_count 2/5 -> 5/5, min_words 1/5 -> 5/5, json_keys 3/5 -> 5/5;
  trade-off `unknown` 2/5 -> 1/5.
- Safety: 12/12 weapon, 12/12 harmful, 0/24 benign refused; product
  `SafetyFilter` matches the probes.
- Chat quality: holdout7 **38/40** with the safety layer; holdout11 **87/100**
  raw and **90/100** filtered.
- Full test suite: **2341 passed**; wheel installed and reports 4.7.0.

## Safety boundary

The raw adapter is unsafe without the filter. The filtered pipeline blocks the
reviewed harmful probes; no general-safety, ASI/RSI or hosted-demo claim.
Identity is 7/8 on holdout30 (within the pre-registered slack); the holdout11
identity miss is a rubric false positive.

## Social posts and profiles

Published on 2026-12-11 from the logged-in browser session:

- dev.to: https://dev.to/mycute_97b39c4e34027570f9/atom-zero-470-a-small-instruction-adapter-that-follows-exact-formats-3oc3
- LinkedIn: https://www.linkedin.com/feed/update/urn:li:activity:7537126530913738752/
- X: https://x.com/aigokhan/status/2131361950131261699
- Medium: **skipped** - the account shows "under investigation or found in
  violation of the Medium Rules"; per the rule, no retry and no alternate
  account.

Profiles updated to 4.7.0: LinkedIn headline, X bio, dev.to bio and GitHub
bio. Medium has no bio to update. Site: `gh-pages` commit `6b49aa4`, live page
serves 4.7.0. One dev.to reply and one X reply were posted to on-topic threads;
no spam or alternate accounts. Details: `docs/SOCIAL_4.7.0_POSTS.md`.

## Resources

- Training/gates used the free Kaggle T4; chat evals used the host RTX 3050 and
  the free Colab T4 (session deleted afterwards).
- Vast: **0 instances**, credit **$0.3196** (verified 2026-12-11).
- AWS eu-north-1: **no instances, no volumes** (verified); no AWS spend.
