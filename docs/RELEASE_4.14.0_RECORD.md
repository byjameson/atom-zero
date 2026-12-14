# Atom Zero 4.14.0 release record

Status: **prepared 2026-12-14**. Eight exact-skill tools (canonical v9), no new
weights, chat path unchanged from 4.13.0. Narrow exact-skill release, not a
general model or ASI/RSI claim.

## Release identity

- Version: **4.14.0**
- Tools: `time_add_minutes`, `date_weekday`, `gcd_integer`,
  `collatz_integer`, `fibonacci_integer`, `factorial_integer`,
  `prime_integer`, `modpow_integer` (all version 9)
- Adapter: `eight-domain-adapter-v28`, bundle
  `7b29b7de5162360e2167803a75e684530501d50fbe6cfa654a10b57b2040f1e1`
- Chat: unchanged 4.13.0 correction adapter

## Gate evidence

- Eight-domain gate: `research/results/skill_v28_eightdomain_gate.json`
  (`all_passed: true`, stage `eight-domain-adapter`). Hidden **28/28** per
  domain; holdout19-26 **100/100** each; locale `Sunday`; chat14 over-routing
  **0/40**; v25 arithmetic/date **100/100 + 100/100**; probes 10/10; router
  29/29.
- Product route gate:
  `research/results/product_route_gate_eightdomain_final.json`
  (`all_passed: true`): holdout17/18 and 19-26 **100/100 direct and 100/100
  routed** each; exactly the eight v9 tools.
- Chat holdout18 remains **40/40** (unchanged 4.13.0 record); broad holdout11
  remains **74/100** caveat.
- Verifier/format pipeline: **64/65** unchanged.
- Full suite: **2742 passed** (`tmp/full_tests_4_14.log`).
- Clean install: `pip install --no-deps --target tmp/install_414
  dist_414/atomzero-4.14.0-py3-none-any.whl`; version 4.14.0, 8 tools,
  `factorial(10)=3628800`, `prime_count(30)=10`, `123^456 mod 789=699`.

## Terminal-Bench note

TB 4.1.0 remains a research evaluation, not a release gate: original subset
**0/3**; the fresh six-task v59 diagnostic is **0/6** (5 zero rewards, 1
harness RuntimeError). See `docs/RESULT_TERMINAL_BENCH_4.1_V59.md`. No benchmark
claim in this release.

## Published targets

| target | URL | verification |
|---|---|---|
| GitHub | https://github.com/byjameson/atom-zero/releases/tag/v4.14.0 | page 200, release tag present |
| PyPI | https://pypi.org/project/atomzero/4.14.0/ | JSON 200, version 4.14.0 |
| Hugging Face | https://huggingface.co/byjameson/atom-zero-1.5b-chat-correction-v25 | page 200, 4.14.0 note |
| ModelScope.cn | https://modelscope.cn/models/byjameson/atom-zero-1.5b-chat-correction-v25 | page 200, 4.14.0 note |
| ModelScope.ai | https://modelscope.ai/models/byjameson/atom-zero-1.5b-chat-correction-v25 | page 200, SPA title matches |
| Site | https://byjameson.github.io/atom-zero/ | page 200, 23 x 4.14.0 |

`gh-pages` deploy commit `1f21112`; main release commit `13fe224`.

## Social posts

- dev.to: https://dev.to/mycute_97b39c4e34027570f9/exact-answers-no-guessing-eight-deterministic-tools-in-a-15b-local-assistant-1ona
- X: https://x.com/aigokhan/status/2132412849213296755
- LinkedIn: https://www.linkedin.com/feed/update/urn:li:activity:7538178899944304641/
- Reddit r/LLMDevs: https://www.reddit.com/r/LLMDevs/comments/1ykj88b/atom_zero_4140_eight_deterministic_tools_next_to/
- Reddit r/LocalLLM: https://www.reddit.com/r/LocalLLM/comments/1ykj8td/atom_zero_4140_a_15b_local_assistant_with_eight/
- Medium: skipped while restricted (per goal.txt, do not republish old versions)

## Claim boundary

Claims are limited to deterministic routing for the eight frozen exact-skill
prompt families and the unchanged 4.13.0 chat correction on holdout18. No
learned-math, general-chat, general-safety, autonomous self-improvement,
hosted-demo or ASI/RSI claim. Raw adapters are unsafe without the safety layer.
