# Atom Zero 4.7.0 social posts and profile updates

Status: **draft before publication.** New posts only; do not edit older posts.
No tokens, private paths, internal test names or process details. Fill the URL
column after each post is published.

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

Tags: `opensource`, `ai`, `llm`, `localfirst`.

URL: pending

## Medium

Import the dev.to article (same content) or post a shortened version with the
same numbers and examples. Do not include private test details. If Medium
limits the account, skip without retrying.

URL: pending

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

URL: pending

## X

Draft (single post or 3-post thread):

> Atom Zero 4.7.0 is out. A filtered 1.5B instruction adapter for local use.
>
> 3-seed fresh holdout: 56/65, 55/65, 56/65 vs 41. Exact sentence counts 4/5,
> number-only 5/5, bullets 5/5. Chat holdout7 38/40 with the safety layer.
>
> Raw adapter is unsafe without the filter. No ASI/RSI claim.
> https://github.com/byjameson/atom-zero/releases/tag/v4.7.0

URL: pending

## Profile updates

- LinkedIn headline and X bio: change 4.6.0 -> **4.7.0** and mention the v10b
  instruction adapter; keep the 4.5.0 identity and 4.4.0 code lines.
- dev.to bio and GitHub bio: same version update.
- Medium has no bio to update.

## Replies

- Check comments on the new posts after publishing; reply only with public
  facts. No tokens, private tests or internal process details.
- Find 1-2 relevant dev.to/X posts about small local models or instruction
  following and reply with a useful, non-spammy note plus the release link.
  Skip if nothing relevant is found; no alternate accounts.

## Claim boundary

4.7.0 is a filtered instruction research release. The raw adapter is unsafe
without the safety layer. No ASI/RSI, general-safety, hosted-demo or complete
moderation claim.
