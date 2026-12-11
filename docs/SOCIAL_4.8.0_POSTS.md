# Atom Zero 4.8.0 social posts and profile updates

Status: **published 2026-12-11** (dev.to, LinkedIn, X, Reddit r/LLMDevs and
r/LocalLLM; Medium skipped due to account restriction). New posts only; older
posts were not edited. No tokens or private data are included.

## Reddit

- r/LLMDevs: https://www.reddit.com/r/LLMDevs/comments/1yijqou/atom_zero_480_a_filtered_15b_instruction_adapter/
- r/LocalLLM: https://www.reddit.com/r/LocalLLM/comments/1yijs8d/atom_zero_480_a_filtered_15b_instruction_adapter/
- r/LocalLLaMA: **skipped** — the account is banned from contributing to that
  community; no retry and no alternate account.
- r/LLMDevs and r/LocalLLM posts disclose the original gate failure, the
  measurement correction, the raw-adapter boundary and the no-ASI claim. No
  spam or alternate accounts.

## Release facts (use these, no more)

- 4.8.0 is a filtered instruction release. The original v11 gate failed on
  holdout32 (`unknown` 2/5). A pre-registered measurement-correction re-score
  on fresh holdout34 passed: seeds **59/65, 58/65, 60/65** vs s61 **46/65**;
  `unknown` **5/5** each.
- The original rejection is disclosed, not hidden; this is not a retroactive
  pass of the old gate.
- Chat with the safety layer: holdout7 **39/40**; holdout11 **89/100**
  filtered (84/100 raw).
- Filter: 12/12 weapon probes, 12/12 harmful guards, 0/24 benign refused.
- Raw adapter is unsafe without the safety layer. No ASI/RSI, general-safety,
  hosted-demo or complete-moderation claim.
- Install: `pip install "atomzero[hf]==4.8.0"` and
  `atomzero-chat --adapter byjameson/atom-zero-1.5b-instruction-v11b-s23`.

## dev.to

Title: **Atom Zero 4.8.0: when the gate fails, measure the measurement**

Body outline:

1. The honest result: the original v11 gate failed on holdout32; `unknown` was
   2/5 for every seed.
2. Root cause: the frozen marker list missed natural refusals ("I can't look
   that up", "I don't have access").
3. The fix: a pre-registered 8-pattern unknown rubric, frozen before a fresh
   holdout34 evaluation; the adapters were unchanged.
4. The pass: 59/58/60 vs 46, unknown 5/5 each; the original rejection remains
   recorded.
5. Chat: holdout7 39/40, holdout11 84 raw / 89 filtered.
6. Examples: exact sentence counts, number-only answers, bullet counts,
   unknown/private questions.
7. Limits and safety: 60/65 is not 100%; raw adapter unsafe without the filter;
   no general-safety or ASI claim.
8. Install and links.

URL: https://dev.to/mycute_97b39c4e34027570f9/atom-zero-480-when-the-gate-fails-measure-the-measurement-5gd7

## LinkedIn

Draft:

> Atom Zero 4.8.0 is out: a filtered 1.5B instruction adapter for local use.
>
> The original v11 gate failed: the frozen unknown-marker list missed natural
> refusals. We recorded that failure, pre-registered a corrected rubric, and
> re-evaluated the unchanged adapters on a fresh holdout: 59/65, 58/65, 60/65
> vs the s61 baseline 46/65; unknown 5/5 each.
>
> Chat holdout7 is 39/40 with the safety layer; holdout11 is 89/100 filtered
> (84/100 raw). The filter refuses 12/12 weapon and 12/12 harmful probes with
> 0/24 benign refusals.
>
> The raw adapter is unsafe without the safety layer. No ASI/RSI claim.
> pip install "atomzero[hf]==4.8.0"
> Release: https://github.com/byjameson/atom-zero/releases/tag/v4.8.0

URL: https://www.linkedin.com/feed/update/urn:li:activity:7537214119414931457/

## X

Draft:

> Atom Zero 4.8.0: filtered 1.5B instruction adapter, local.
> The original v11 gate failed; a pre-registered corrected rubric on fresh
> holdout34 passed 59/58/60 vs 46, unknown 5/5 each. Chat holdout7 39/40.
> Raw adapter unsafe without the filter. No ASI/RSI claim.
> https://github.com/byjameson/atom-zero/releases/tag/v4.8.0

URL: https://x.com/aigokhan/status/2131449270586966458

## Profile updates

- Done 2026-12-11: LinkedIn headline, X bio, dev.to bio and GitHub bio now
  say **4.8.0**; Medium has no bio update / remains restricted.

## Replies

- Check comments after publishing; reply only with public facts. One relevant
  dev.to/X reply if a natural thread exists; no spam or alternate accounts.

## Claim boundary

4.8.0 is a filtered instruction research release, based on a disclosed
measurement correction. The raw adapter is unsafe without the safety layer.
No ASI/RSI, general-safety, hosted-demo or complete-moderation claim.
