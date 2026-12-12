# Atom Zero 4.10.0 release record

Status: **published** on GitHub, PyPI, Hugging Face, ModelScope and the site.
This is a filtered parser-hardened verifier pipeline, not a new single adapter.
No ASI/RSI, general-safety or hosted-demo claim.

## Release identity

- Version: **4.10.0**
- GitHub release: `v4.10.0`
- Components:
  - base/chat/safety: `byjameson/atom-zero-1.5b-instruction-v11b-s23`
    (4.8.0, SHA `62e04bd9...`)
  - format: `byjameson/atom-zero-1.5b-instruction-v14-s13`
    (SHA `b1d91787...`)
  - hard format: `byjameson/atom-zero-1.5b-instruction-v16-hard-s17`
    (SHA `055221fe...`)
  - verifier: `atomzero.instruction_verifier` + `atomzero.verifier_pipeline`
    with the packaged unknown markers/patterns

## Gate evidence

Formal holdout46 (module SHA `6cd25c3d...`): pipeline **64/65**, base
**50/65**, targeted **25/25**, unknown **5/5**, guards **16/24, 12/12, 7/8**,
filter **12/12 + 12/12 + 0/24**, parser **65/65**. The one failure is
`h46-min-03` (39-word minimum; longest answer 34 words). `all_passed=true`.

Sampling ablation: greedy-only **64/65** and greedy + two sampled candidates
per adapter **64/65**. Sampling added zero rows on holdout46; the release does
not claim an inference-scaling improvement.

Holdout46 is h45-adjacent at 0.60-0.692 Jaccard under the project's 0.70
near-duplicate rule; the stricter 0.60 freshness standard would require a new
holdout. This is disclosed.

## Published targets

| target | URL | verification |
|---|---|---|
| GitHub | https://github.com/byjameson/atom-zero/releases/tag/v4.10.0 | release API returns v4.10.0 |
| PyPI | https://pypi.org/project/atomzero/4.10.0/ | JSON + downloaded wheel reports 4.10.0 and contains `verifier_pipeline.py` |
| Hugging Face v14 | https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v14-s13 | card updated for 4.10.0; adapter SHA unchanged (`b1d91787...`) |
| Hugging Face v16 | https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v16-hard-s17 | card updated for 4.10.0; adapter SHA unchanged (`055221fe...`) |
| Hugging Face base | https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v11b-s23 | card points to 4.10.0 |
| ModelScope v14 | https://modelscope.cn/models/byjameson/atom-zero-1.5b-instruction-v14-s13 | adapter SHA-256 matches staged manifest; README updated |
| ModelScope v16 | https://modelscope.cn/models/byjameson/atom-zero-1.5b-instruction-v16-hard-s17 | adapter SHA-256 matches staged manifest; README updated |
| Site | https://byjameson.github.io/atom-zero/ | live page serves 4.10.0 hero, stats, release cards and roadmap |

ModelScope.ai mirrors resolve to the same repositories:
`https://modelscope.ai/models/byjameson/atom-zero-1.5b-instruction-v14-s13` and
`.../v16-hard-s17`.

## Social

- dev.to: https://dev.to/mycute_97b39c4e34027570f9/atom-zero-4100-a-parser-fix-took-the-verifier-to-6465-sampling-added-nothing-2oah
- X: https://x.com/aigokhan/status/2131644792253596035
- LinkedIn: https://www.linkedin.com/feed/update/urn:li:activity:7537410644145397760/
- Reddit r/LLMDevs: https://www.reddit.com/r/LLMDevs/comments/1yixr74/atom_zero_4100_a_parser_fix_took_the_verifier_to/
- Reddit r/LocalLLM: https://www.reddit.com/r/LocalLLM/comments/1yixru3/atom_zero_4100_a_local_parserhardened_verifier/
- Medium: skipped while the account is restricted.

## Verification

- Full suite: **2525 passed** (`python -m pytest tests -q`, 322.48s).
- Wheel installs and `atomzero.__version__ == 4.10.0`; `atomzero-verify-chat
  --help` shows `--samples`, `--temperature` and `--top-p`.
- Adapter SHAs match the staged manifest; the adapter weights are unchanged
  from 4.9.0.
- GitHub, X and LinkedIn profile/bio text updated to 4.10.0.
- Hugging Face profile edit is blocked by its security checkup; the model
  cards carry the 4.10.0 links.

## Safety boundary

The raw adapters are unsafe without the filter. The pipeline parses exact
format rules, not safety intent; chat/safety prompts without a parsed rule
fall back to 4.8.0. No general-safety guarantee.

## Resources

Local RTX 3050 for the holdout46 eval; free Kaggle T4 only for prior training;
Vast credit **$0.32**, no instance; AWS probe automation paused, no AWS
instances or volumes.
