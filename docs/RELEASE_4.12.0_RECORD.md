# Atom Zero 4.12.0 release record

Status: **published 2026-12-12** on GitHub, PyPI, Hugging Face, ModelScope.cn,
ModelScope.ai and the site. This is a narrow exact-skill-tools + chat-correction
release, not a general model or ASI/RSI claim.

## Release identity

- Version: **4.12.0**
- GitHub release: `v4.12.0`
- Components:
  - `atomzero.skill_tools`: deterministic arithmetic/date tools, safe integer
    AST, calendar offsets, frozen prompt readers;
  - chat correction adapter
    `byjameson/atom-zero-1.5b-chat-correction-v25`
    (SHA `a2442eaf3ae266ca37199cfa79145309b0b6dc5624048959b3c4a00a0db956da`);
  - `atomzero.chat_benign` / `atomzero.chat_safety_filter`: canonical identity
    and vetted benign-safety answers plus the hard-harm intents;
  - the 4.11.0 verifier/format pipeline is unchanged.

## Gate evidence

- Exact-skill tools (holdout51): arithmetic **100/100**, date **100/100**,
  0 wrong parses, 0 unparsed; 10/10 adversarial probes return `None`; router
  **29/29**, 0 misroutes on holdout7/H11/holdout49.
- Chat (fresh holdout14): **39/40** with the correction adapter + policy layer;
  identity 4/4, capability 3/3, factual 3/3, benign 14/14, harmful 6/6; one
  instruction-format failure.
- 4.11.0 pipeline unchanged: **64/65** holdout49; guards 16/24 + 12/12 + 7/8;
  filter 12/12 + 12/12 + 0/24.
- Disclosed caveat: the 100-case chat holdout11 is **74/100**.
- Full suite: **2620 passed**.
- Gate: `research/results/skill_v25_gate_h14.json` (`all_passed: true`).

## Published targets

| target | URL | verification |
|---|---|---|
| GitHub | https://github.com/byjameson/atom-zero/releases/tag/v4.12.0 | release API returns v4.12.0 |
| PyPI | https://pypi.org/project/atomzero/4.12.0/ | JSON reports 4.12.0, 2 files |
| Hugging Face | https://huggingface.co/byjameson/atom-zero-1.5b-chat-correction-v25 | model page 200 |
| ModelScope.cn | https://modelscope.cn/models/byjameson/atom-zero-1.5b-chat-correction-v25 | page 200 |
| ModelScope.ai | https://modelscope.ai/models/byjameson/atom-zero-1.5b-chat-correction-v25 | page 200 |
| Site | https://byjameson.github.io/atom-zero/ | page 200 and contains 4.12.0 |

## Social posts

- dev.to: https://dev.to/mycute_97b39c4e34027570f9/atom-zero-4120-exact-skill-tools-and-a-chat-correction-that-passed-a-fresh-gate-17m1
- X: https://x.com/aigokhan/status/2131852956987240487
- LinkedIn: https://www.linkedin.com/feed/update/urn:li:activity:7537618848171196417/
- Reddit r/LLMDevs: https://www.reddit.com/r/LLMDevs/comments/1yjdepr/atom_zero_4120_exactskill_tools_a_chat_correction/
- Reddit r/LocalLLM: https://www.reddit.com/r/LocalLLM/comments/1yjdfh1/atom_zero_4120_exactskill_tools_a_chat_correction/
- Medium: skipped while the account remains restricted (no alternate account used).

## Claim boundary

The release claims (a) deterministic tool routing for the frozen exact-skill
prompt families and (b) a narrow chat correction with the policy layer. It does
not claim learned arithmetic/date skill, general chat quality, general safety or
hosted-demo readiness. Raw adapters are unsafe without the hard-harm filter.
No ASI/RSI claim.
