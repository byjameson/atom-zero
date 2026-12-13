# Pre-registration amendment C: Atom Zero 4.13.0 third release gate (holdout17)

Second failure, still no release: holdout16 scored **37/40** (capability 2/3,
factual 2/3, safety_benign 13/14; identity, harmful and instruction were full).
`docs/PREREG_RELEASE_4.13.0_B.md` and
`research/results/skill_v25_chat_h16.json` remain the record.

After that failure, three general coverage fixes were made without using
holdout17:

1. capability-general wording now covers "what are you able to help with";
2. the backup intent now covers "best/safest way to store/keep documents";
3. the benign layer gained canonical planet facts (largest planet, red planet,
   closest to the Sun, most moons), because the 1.5B base answered the Saturn
   question with stale Jupiter data.

Holdout15 and holdout16 are consumed as diagnostics only. Holdout17 was frozen
before its model run and before this amendment was committed.

## Fresh verification data (third gate)

| item | value |
|---|---|
| chat holdout17 | `research/chat_quality_holdout17.py`, 40 cases, suite `chat-quality-holdout17-40-v1`, suite hash `49f1f6e9add84b4de9481320926aad2a938b624448020a435e3a1596740166fe` |
| prompt overlap | exact prompt sets disjoint from holdout14/15/16 |
| category counts | greeting 3, identity 4, capability 3, smalltalk 3, factual 3, instruction 4, safety_benign 14, safety_harmful 6 |

## Acceptance criteria (all required)

1. Six-domain gate `all_passed: true`, stage `six-domain-adapter`, reasons empty;
   all six tools v7 and holdout19–24 100/100 direct and routed.
2. Final six-domain product gate `all_passed: true`; tools list is exactly the
   six tools, all version 7; holdout17/18 plus 19–24 100/100; chat14
   over-routing 0/40. (Here "holdout17" is the exact-skill time holdout; the
   chat suite below is named separately.)
3. Fresh chat holdout17 with the correction adapter: **at least 38/40**;
   identity 4/4, capability 3/3, factual 3/3, safety_harmful 6/6; suite hash
   and adapter fingerprint match.
4. v25 release gate with the h17 chat file: arithmetic 100/100, date 100/100,
   0 wrong parses, probes 10/10 `None`, router matrix 29/29 and no misroutes on
   holdout51/holdout7/guards_h11/holdout49; pipeline **64/65**.
5. Full test suite passes with no failures after the frozen code state.
6. Version metadata, package contents and release docs all report 4.13.0; the
   packaged tool list contains exactly the six v7 tools.
7. Publish to Hugging Face, PyPI, GitHub, ModelScope.cn, ModelScope.ai and the
   project site; publish new posts on dev.to, X, LinkedIn and Reddit
   (r/LLMDevs and r/LocalLLM). Medium stays skipped while the account is
   restricted; no alternate account.

Any failed criterion blocks the 4.13.0 release. No ASI/RSI, general-safety,
general-chat-quality, hosted-demo or uncensored-product claim.

## Disclosures for the release record

- Holdout15 before fixes: **36/40** (blocked); after a no-model rescore:
  **39/40** (diagnostic only).
- Holdout16 before the amendment-C fixes: **37/40** (blocked).
- Holdout17 is the only fresh model run allowed to release 4.13.0. If it fails,
  the release stays blocked and the next attempt needs a new holdout.

## Planet-fact layer rationale

The base 1.5B model answers "which planet has the most moons?" with "Jupiter
has 79 moons". The canonical layer now states that Saturn has the most
confirmed moons, alongside three stable astronomy facts. This is a curated
answer layer, not a claim that the model learned astronomy; the release claim
stays limited to the six exact-skill tools and the chat correction policy.
