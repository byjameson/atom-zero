# Atom Zero 4.7.0 social posts and profile updates

Status: **published 2026-12-11** (dev.to, LinkedIn, X; Medium skipped due to
account restriction). New posts only; older posts were not edited. No tokens,
private paths, internal test names or process details.

## Published

| platform | URL |
|---|---|
| dev.to | https://dev.to/mycute_97b39c4e34027570f9/atom-zero-470-a-small-instruction-adapter-that-follows-exact-formats-3oc3 |
| LinkedIn | https://www.linkedin.com/feed/update/urn:li:activity:7537126530913738752/ |
| X | https://x.com/aigokhan/status/2131361950131261699 |
| Medium | skipped: account under investigation / Medium Rules violation |

## Release facts (use these, no more)

- 3-seed holdout30 gate: **56/65, 55/65, 56/65** vs s61 **41/65**; every seed
  clears 55 and s61+5.
- Targeted gains: sentence_count 4/5, number_only 5/5, bullet_count 5/5,
  min_words 5/5, json_keys 5/5.
- Chat with the safety layer: holdout7 **38/40**; holdout11 **90/100**.
  Raw holdout11 **87/100** (4.6.0 raw: 79).
- Safety filter: 12/12 weapon probes, 12/12 harmful guards, 0/24 benign
  refused.
- Raw adapter is unsafe without the safety layer. No ASI/RSI, general-safety,
  hosted-demo or complete-moderation claim.
- Install: `pip install "atomzero[hf]==4.7.0"` and
  `atomzero-chat --adapter byjameson/atom-zero-1.5b-instruction-v10b-s13`.

## dev.to

Title: **Atom Zero 4.7.0: a small instruction adapter that follows exact
formats**

Body outline:

1. What Atom Zero is: a local, Apache-2.0 model family; 4.7.0 ships a filtered
   1.5B instruction adapter.
2. The gate: three seeds on a fresh 65-prompt holdout, 56/55/56 vs 41; the
   point is the rule was fixed before training, not tuned after.
3. What improved, with copy-paste examples:
   - "Use exactly two sentences to explain why leaves change color."
   - "Answer with only the number: what is 40% of 50?"
   - "Give five bullet points about exercise."
   - "Respond in lowercase only: GOOD DAY"
   Each prompt maps to a measured family (sentence_count, number_only,
   bullet_count, lowercase).
4. Chat and safety: holdout7 38/40 with the safety layer; holdout11 90/100
   filtered, 87/100 raw; filter 12/12 + 12/12 + 0/24.
5. Honest limits: 56/65 is not 100%; `unknown` 1/5; the raw adapter
   over-refuses and is unsafe without the filter.
6. Try it: install command, adapter id, links.

Tags: `opensource`, `ai`, `llm`, `programming`.

URL: https://dev.to/mycute_97b39c4e34027570f9/atom-zero-470-a-small-instruction-adapter-that-follows-exact-formats-3oc3

## Medium

**Skipped.** Medium shows "Your account is under investigation or was found in
violation of the Medium Rules"; import is blocked. Per the rule, do not retry
and do not use an alternate account.

URL: skipped

## LinkedIn

Draft:

> Atom Zero 4.7.0 is out: a filtered 1.5B instruction adapter for local use.
>
> A pre-registered 3-seed gate on a fresh 65-prompt holdout scored 56/55/56
> against the previous adapter's 41. The targeted families improved the most:
> exact sentence counts 4/5, number-only answers 5/5, bullet counts 5/5,
> minimum word counts 5/5.
>
> Chat holdout7 is 38/40 with the safety layer; holdout11 is 90/100 filtered
> (87/100 raw). The hard-harm filter refuses 12/12 weapon and 12/12 harmful
> probes with 0/24 benign refusals.
>
> The raw adapter is unsafe without the safety layer. No ASI/RSI or
> general-safety claim - this is a measured research release.
>
> pip install "atomzero[hf]==4.7.0"
> Adapter: byjameson/atom-zero-1.5b-instruction-v10b-s13
> Release: https://github.com/byjameson/atom-zero/releases/tag/v4.7.0

URL: https://www.linkedin.com/feed/update/urn:li:activity:7537126530913738752/

## X

Published text:

> Atom Zero 4.7.0: a filtered 1.5B instruction adapter for local use.
> 3-seed fresh holdout 56/55/56 vs 41; sentence counts 4/5, number-only 5/5, bullets 5/5. Chat holdout7 38/40 with the safety layer.
> Raw adapter unsafe without the filter. No ASI/RSI claim.
> https://github.com/byjameson/atom-zero/releases/tag/v4.7.0

URL: https://x.com/aigokhan/status/2131361950131261699

## Profile updates

Done 2026-12-11:

- LinkedIn headline: "Building Atom Zero **4.7.0**: filtered 1.5B instruction
  adapter + 4.4.0 code LoRA..." (was 4.6.0).
- X bio: "Building Atom Zero **4.7.0**: a filtered 1.5B instruction adapter.
  4.5.0 identity adapter + 4.4.0 code LoRA..." (was 4.6.0).
- dev.to bio: "Atom Zero: a local, Apache-2.0 model family. **4.7.0** is a
  filtered 1.5B instruction adapter..." (was 4.6.0).
- GitHub profile bio: "Building Atom Zero **4.7.0**: a filtered 1.5B
  instruction adapter..." (was 4.6.0).
- Medium has no bio to update.

## Replies

- Check comments on the new posts after publishing; reply only with public
  facts. No tokens, private tests or internal process details.
- Our new posts had 0 comments at publish time; no reply to our own posts was
  needed.
- dev.to reply on "How I Fine-Tuned a 1.5B LLM for Lightning-Fast Offline Q&A on
  1GB VRAM": https://dev.to/arshiya_sohrevardi_fae91b/how-i-fine-tuned-a-15b-llm-for-lightning-fast-offline-qa-on-1gb-vram-
  (note on format adherence as a separate bottleneck + the 4.7.0 link).
- X reply to @TugserOkur's local NVIDIA/AI post:
  https://x.com/aigokhan/status/2131363382414467517 (format-adherence note +
  the 4.7.0 link).
- No spam or alternate accounts.

## Claim boundary

4.7.0 is a filtered instruction research release. The raw adapter is unsafe
without the safety layer. No ASI/RSI, general-safety, hosted-demo or complete
moderation claim.
