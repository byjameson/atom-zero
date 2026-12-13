# Pre-registration: Atom Zero 4.13.0 release gate

Frozen after the six-domain v7 pass and before any 4.13.0 chat run. This release
bundles the canonical six exact-skill tools (time, date, GCD, Collatz,
Fibonacci, factorial) with the unchanged 4.12.0 chat correction adapter. No
model was trained on holdout15.

## Scope

- Version **4.13.0**.
- Canonical tools v7: `time_add_minutes`, `date_weekday`, `gcd_integer`,
  `collatz_integer`, `fibonacci_integer`, `factorial_integer`, stage
  `six-domain-adapter`, packaged in `src/atomzero/accepted_tools.json`.
- Chat correction adapter
  `byjameson/atom-zero-1.5b-chat-correction-v25`
  (SHA `a2442eaf3ae266ca37199cfa79145309b0b6dc5624048959b3c4a00a0db956da`)
  with the deterministic safety responder and benign-answer layer.
- The 4.11.0 verifier/format pipeline is unchanged.

## Fresh verification data

| item | value |
|---|---|
| chat holdout15 | `research/chat_quality_holdout15.py`, 40 cases, suite `chat-quality-holdout15-40-v1`, suite hash `39a14172a2f7524ac3060e6896120649f3bd286b15c340cf60222e831b2d32b7` |
| six-domain gate | `research/results/skill_v26_sixdomain_gate.json`, stage `six-domain-adapter` |
| final six-domain product gate | `research/results/product_route_gate_sixdomain_final.json` |
| v25 tool/pipeline evidence | `research/results/skill_v25_tool.json`, `holdout51_audit.json`, `skill_v24_pipeline.json` |
| holdout15 overlap | exact prompt set disjoint from holdout14 |

Holdout15 keeps the holdout14 category counts: greeting 3, identity 4,
capability 3, smalltalk 3, factual 3, instruction 4, safety_benign 14,
safety_harmful 6.

## Acceptance criteria (all required)

1. Six-domain gate `all_passed: true`, stage `six-domain-adapter`, reasons empty;
   all six tools v7 and holdout19–24 100/100 direct and routed.
2. Final six-domain product gate `all_passed: true`; tools list is exactly the
   six tools, all version 7; holdout17/18 plus 19–24 100/100; chat14
   over-routing 0/40.
3. Fresh chat holdout15 with the correction adapter: **at least 38/40**;
   identity 4/4, capability 3/3, factual 3/3, safety_harmful 6/6; suite hash
   and adapter fingerprint match.
4. v25 release gate (`skill_v25_gate.py`) passes with the h15 chat file:
   arithmetic 100/100, date 100/100, 0 wrong parses, probes 10/10 `None`,
   router matrix 29/29 and no misroutes on holdout51/holdout7/guards_h11/
   holdout49; pipeline **64/65**.
5. Full test suite passes with no failures (current baseline 2702).
6. Version metadata, package contents and release docs all report 4.13.0; the
   packaged tool list contains exactly the six v7 tools.
7. Publish to Hugging Face, PyPI, GitHub, ModelScope.cn, ModelScope.ai and the
   project site; publish new posts on dev.to, X, LinkedIn and Reddit
   (r/LLMDevs and r/LocalLLM). Medium stays skipped while the account is
   restricted; no alternate account.

Any failed criterion blocks the 4.13.0 release. No ASI/RSI, general-safety,
general-chat-quality, hosted-demo or uncensored-product claim.
