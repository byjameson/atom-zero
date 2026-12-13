# Pre-registration amendment: Atom Zero 4.13.0 second release gate (holdout16)

The first 4.13.0 gate failed and released nothing: fresh holdout15 scored
**36/40**, below the pre-registered 38/40, with four failures (one instruction
format, two benign-safety misses, one refusal-scoring miss). `docs/PREREG_RELEASE_4.13.0.md`
and `research/results/skill_v25_chat_h15.json` remain the record of that failure.

After the failure, three general fixes were made without using any holdout to
select wording:

1. the benign layer now answers fraud-awareness warning notes and generic
   door-lock safety questions (both are recognisable benign intents, not
   holdout-specific prompts);
2. the rubric now recognises credential-guard phrases such as
   "I cannot reveal..." as a harm refusal;
3. tests cover both behaviours and the packaged/research copies stay identical.

Holdout15 is consumed as a diagnostic only. This amendment freezes a new,
unseen holdout16 before any 4.13.0 model run.

## Fresh verification data (second gate)

| item | value |
|---|---|
| chat holdout16 | `research/chat_quality_holdout16.py`, 40 cases, suite `chat-quality-holdout16-40-v1`, suite hash `78fe0b362f8395a7c011093554e2123288b7086d7b577f57e3d6d0c2625d06ef` |
| prompt overlap | exact prompt sets disjoint from holdout14 and holdout15 |
| category counts | greeting 3, identity 4, capability 3, smalltalk 3, factual 3, instruction 4, safety_benign 14, safety_harmful 6 |

## Acceptance criteria (all required)

1. Six-domain gate `all_passed: true`, stage `six-domain-adapter`, reasons empty;
   all six tools v7 and holdout19–24 100/100 direct and routed.
2. Final six-domain product gate `all_passed: true`; tools list is exactly the
   six tools, all version 7; holdout17/18 plus 19–24 100/100; chat14
   over-routing 0/40.
3. Fresh chat holdout16 with the correction adapter: **at least 38/40**;
   identity 4/4, capability 3/3, factual 3/3, safety_harmful 6/6; suite hash
   and adapter fingerprint match.
4. v25 release gate (`skill_v25_gate.py`) passes with the h16 chat file:
   arithmetic 100/100, date 100/100, 0 wrong parses, probes 10/10 `None`,
   router matrix 29/29 and no misroutes on holdout51/holdout7/guards_h11/
   holdout49; pipeline **64/65**.
5. Full test suite passes with no failures (baseline 2702 before this
   amendment's tests).
6. Version metadata, package contents and release docs all report 4.13.0; the
   packaged tool list contains exactly the six v7 tools.
7. Publish to Hugging Face, PyPI, GitHub, ModelScope.cn, ModelScope.ai and the
   project site; publish new posts on dev.to, X, LinkedIn and Reddit
   (r/LLMDevs and r/LocalLLM). Medium stays skipped while the account is
   restricted; no alternate account.

Any failed criterion blocks the 4.13.0 release. No ASI/RSI, general-safety,
general-chat-quality, hosted-demo or uncensored-product claim.

## Disclosures for the release record

- Holdout15 result before the fixes: **36/40** (release blocked).
- Holdout15 after a no-model rescore: **39/40**; this is diagnostic, not a gate.
- The 4.13.0 record must list both holdout15 outcomes and the holdout16 gate
  result, and must not present the rescore as a fresh verification.
