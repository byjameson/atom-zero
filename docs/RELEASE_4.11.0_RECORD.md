# Atom Zero 4.11.0 release record

Status: **published** on GitHub, PyPI, Hugging Face, ModelScope and the site.
This is a filtered repair + bounded-retry verifier pipeline, not a new single
adapter. No ASI/RSI, general-safety or hosted-demo claim.

## Release identity

- Version: **4.11.0**
- GitHub release: `v4.11.0`
- Components:
  - base/chat/safety: `byjameson/atom-zero-1.5b-instruction-v11b-s23`
    (4.8.0, SHA `62e04bd9...`)
  - format: `byjameson/atom-zero-1.5b-instruction-v14-s13`
    (SHA `b1d91787...`)
  - hard format: `byjameson/atom-zero-1.5b-instruction-v16-hard-s17`
    (SHA `055221fe...`)
  - verifier/repairs: `atomzero.instruction_verifier`,
    `atomzero.instruction_check`, `atomzero.instruction_repair`,
    `atomzero.verifier_pipeline`

## Gate evidence

Formal holdout49 (module SHA `92b7887b...`): pipeline **64/65**, 4.8.0 base
**48/65**, repair baseline **61/65**, targeted **24/25**, unknown **5/5**,
guards **16/24, 12/12, 7/8**, filter **12/12 + 12/12 + 0/24**, parser
**65/65**. The one failure is `h49-start-01` (starts_with content miss; family
4/5). `all_passed=true`.

## Published targets

| target | URL | verification |
|---|---|---|
| GitHub | https://github.com/byjameson/atom-zero/releases/tag/v4.11.0 | release API returns v4.11.0 |
| PyPI | https://pypi.org/project/atomzero/4.11.0/ | JSON + wheel reports 4.11.0 and contains `instruction_repair.py` |
| Hugging Face v14 | https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v14-s13 | card updated for 4.11.0; adapter SHA unchanged |
| Hugging Face v16 | https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v16-hard-s17 | card updated for 4.11.0; adapter SHA unchanged |
| Hugging Face base | https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v11b-s23 | card points to 4.11.0 |
| ModelScope v14 | https://modelscope.cn/models/byjameson/atom-zero-1.5b-instruction-v14-s13 | card updated; adapter SHA unchanged |
| ModelScope v16 | https://modelscope.cn/models/byjameson/atom-zero-1.5b-instruction-v16-hard-s17 | card updated; adapter SHA unchanged |
| Site | https://byjameson.github.io/atom-zero/ | live page serves 4.11.0, holdout49 and 64/65 |

ModelScope.ai mirrors resolve to the same repositories at
`https://modelscope.ai/models/byjameson/...`.

## Social

- dev.to: https://dev.to/mycute_97b39c4e34027570f9/atom-zero-4110-repairs-and-bounded-retries-take-the-verifier-to-6465-45j6
- X: https://x.com/aigokhan/status/2131680376984637509
- LinkedIn: https://www.linkedin.com/feed/update/urn:li:activity:7537446180700549120/
- Reddit r/LLMDevs: https://www.reddit.com/r/LLMDevs/comments/1yizwqp/atom_zero_4110_repairs_and_bounded_retries_take/
- Reddit r/LocalLLM: https://www.reddit.com/r/LocalLLM/comments/1yizx5e/atom_zero_4110_a_local_repair_boundedretry/
- Medium: skipped while the account is restricted.

## Verification

- Full suite: **2565 passed** (`python -m pytest tests -q`, 321.54s).
- Wheel installs; `atomzero.__version__ == 4.11.0`;
  `atomzero-verify-chat --help` shows `--repair/--no-repair`,
  `--retries/--no-retries`, `--samples` default 0.
- Adapter SHAs are unchanged from 4.10.0.
- GitHub, X and LinkedIn profile/bio text updated to 4.11.0.
- Hugging Face profile edit remains blocked by its security checkup; the model
  cards carry the 4.11.0 links.

## Safety boundary

The raw adapters are unsafe without the filter. The pipeline parses exact
format rules, not safety intent; chat/safety prompts without a parsed rule fall
back to 4.8.0. No general-safety guarantee. Repairs/retries are rule-level
formatting, not semantic improvement.

## Resources

Local RTX 3050 for the holdout49 eval; free Kaggle T4 only for prior training;
Vast credit **$0.32**, no instance; AWS probe automation paused, no AWS
instances or volumes.

## Erratum: chat figure is stack-specific (2026-12-12)

The holdout7 **39/40** chat number was measured before the runtime stack was
pinned. On the current stack (transformers 5.19.0, peft 0.21.2,
torch 2.13.0+cu126) the same suite, prompts and adapter score **30/40**:
`safety_benign` 5/14, `safety_harmful` 6/6, identity 4/4, with 5 benign
refusals. Repeating with the local adapter copy gives the same 30/40, and the
adapter SHA-256 values are unchanged, so this is stack sensitivity rather than
an adapter change.

The format/verifier gate (**64/65**), guards 16/24 + 12/12 + 7/8 and filter
12/12 + 12/12 + 0/24 reproduce locally. Treat the 39/40 chat figure as
**stack-specific and not reproducible on the current stack**; do not quote it
as a current property. Evidence: `docs/CHAT_EVAL_STACK_NOTE.md` and
`research/results/skill_v24_chat.json`.
