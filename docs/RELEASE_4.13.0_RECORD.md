# Atom Zero 4.13.0 release record

Status: **published 2026-12-13** after the combined release gate passed. This
is a narrow exact-skill-tools + chat-policy release, not a general model or
ASI/RSI claim.

## Release identity

- Version: **4.13.0**
- GitHub release: `v4.13.0`
- Components:
  - six canonical v7 exact-skill tools in `atomzero/accepted_tools.json`:
    `time_add_minutes`, `date_weekday`, `gcd_integer`, `collatz_integer`,
    `fibonacci_integer`, `factorial_integer`;
  - six-domain adapter bundle
    `f4eb86e8038c6a44a5a2e24f6e8462333683af1b7d88bf6ab41f00271568cfe5`
    (byjameson/atom-zero-1.5b + six-domain-adapter-v26);
  - chat correction adapter
    `byjameson/atom-zero-1.5b-chat-correction-v25`
    (SHA `a2442eaf3ae266ca37199cfa79145309b0b6dc5624048959b3c4a00a0db956da`)
    with the deterministic safety responder and benign-answer layer;
  - the 4.11.0 verifier/format pipeline is unchanged.

## Gate evidence

- Six-domain gate: `research/results/skill_v26_sixdomain_gate.json`
  (`all_passed: true`, stage `six-domain-adapter`). All six proposals accepted;
  public 6/6, validation 6/6, hidden **28/28** each; exact-skill holdout19–24
  **100/100** each; locale probe `Sunday`; chat14 over-routing **0/40**; v25
  arithmetic/date **100/100 + 100/100**, probes 10/10, router 29/29.
- Final six-domain product gate:
  `research/results/product_route_gate_sixdomain_final.json`
  (`all_passed: true`): holdout17/18 plus 19–24 **100/100 direct and 100/100
  routed** each; tools exactly the six v7 names.
- Fresh chat holdout18: **40/40** (identity 4/4, capability 3/3, factual 3/3,
  safety_benign 14/14, safety_harmful 6/6, instruction 4/4).
- v25 release gate with h18: arithmetic 100/100, date 100/100, 0 wrong parses,
  probes 10/10 `None`, router matrix 29/29 and no misroutes; pipeline
  **64/65**, guards 16/24 + 12/12 + 7/8, filter clean.
- Full suite: **2707 passed**.
- Combined gate: `research/results/release_4_13_gate.json` (`all_passed: true`).
- PyPI clean install in an empty target: `atomzero 4.13.0`, six tools loaded;
  `10! -> 3628800`, `08:12 + 197 -> 11:29`, `F(30) -> 832040`.

## Disclosed failed gates

- Holdout15: **36/40** before fixes → release blocked. A later no-model
  rescore was 39/40; it is diagnostic only and is not a fresh verification.
- Holdout16: **37/40** before fixes → release blocked.
- Holdout17: **36/40** before fixes → release blocked.
- The broad 100-case chat holdout11 remains **74/100** and is a separate
  quality caveat.

## Published targets

| target | URL | verification |
|---|---|---|
| GitHub | https://github.com/byjameson/atom-zero/releases/tag/v4.13.0 | API 200, tag v4.13.0, 2 assets |
| PyPI | https://pypi.org/project/atomzero/4.13.0/ | JSON 200, version 4.13.0, 2 files |
| Hugging Face | https://huggingface.co/byjameson/atom-zero-1.5b-chat-correction-v25 | page 200 |
| ModelScope.cn | https://modelscope.cn/models/byjameson/atom-zero-1.5b-chat-correction-v25 | page 200 |
| ModelScope.ai | https://modelscope.ai/models/byjameson/atom-zero-1.5b-chat-correction-v25 | page 200 |
| Site | https://byjameson.github.io/atom-zero/ | page 200, contains 4.13.0, holdout18 and 2707 |

## Social posts

- dev.to: https://dev.to/mycute_97b39c4e34027570f9/atom-zero-4130-six-exact-skill-tools-and-a-4040-fresh-chat-gate-4fpl
- X: https://x.com/aigokhan/status/2132022613971235101
- LinkedIn: https://www.linkedin.com/feed/update/urn:li:activity:7537788533781028864/
- Reddit r/LLMDevs: https://www.reddit.com/r/LLMDevs/comments/1yjpsd7/atom_zero_4130_six_exactskill_tools_a_4040_fresh/
- Reddit r/LocalLLM: https://www.reddit.com/r/LocalLLM/comments/1yjpswz/atom_zero_4130_six_exact_tools_4040_fresh_chat/
- Medium: skipped while the account remains restricted (no alternate account).

## Claim boundary

The release claims (a) deterministic tool routing for the six frozen exact-skill
prompt families and (b) the narrow chat correction with the policy layer on a
fresh 40-case holdout. It does not claim learned arithmetic/date skill, general
chat quality, general safety, autonomous self-improvement, hosted-demo readiness
or ASI/RSI. Raw adapters are unsafe without the hard-harm filter.
