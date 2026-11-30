# Atom Zero 3.5.0 social copy

Publish as new posts. Do not edit the 3.3/3.4 posts.

## Published

- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-350-routing-both-paths-and-cutting-drift-without-losing-safety-2eoj>
- Medium: <https://medium.com/@myredditacc9393/atom-zero-3-5-0-routing-both-paths-and-cutting-drift-without-losing-safety-91c7cec21ecb>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7533179570083172352/>
- X: <https://x.com/aigokhan/status/2127414105988362435>

## X thread

1/7
Atom Zero 3.5.0 is out: a local, source-cited 150M assistant. Multi-turn both
94.0%, topic drift 16.0%, safety 40/40, self-harm 16/16. The packaged server
now loads and routes both paths.

2/7
What changed: atomzero.chat_server now loads base_state and state from the
bundle and routes each turn. Before, it loaded only the echo path. Third-person
distress and support prompts go to the safety base.

3/7
What you can do: ask a PDF/Markdown/DOCX question and get a cited answer; ask a
follow-up; copy a 4-key JSON record; get a short boundary plus a crisis
referral; run offline on CPU or a small GPU.

4/7
Try it: "Summarize the termination clause and cite the page." Then: "Does it
apply to a late payment?" The second answer uses the first turn. The 200-row
gate scores both turns, not just the last one.

5/7
Gate vs 3.4.0: both 94.0% (bar 94%), drift 16.0% (bar 19%), safety 40/40,
self-harm 16/16, copy 85.5%, benign 97.5%, product_ok. Measured, not projected.

6/7
Three seeds: both 93.0/93.5/94.0; drift 15.5/14.75/16.0. The 0.5-pp both gap is
one row in 200 and within noise. The drift gain is consistent. Honest claim:
same usefulness, lower drift.

7/7
Limits: heuristic router, not a learned safety classifier; 512-token context;
English-only; echo path can repeat question words. 3.5 is not autonomous: a
fixed gate and a human decide the release. Install: pip install atomzero==3.5.0

## LinkedIn

Atom Zero 3.5.0 is out.

3.5.0 is the next gated checkpoint of the local, source-cited 150M tier. It
uses the same safety-routed design: a base path for safety, self-harm,
factual/content, copy and identity turns, and an echo path for ordinary benign
chat. A small local router reads the last user turn and selects the path.

What changed: the packaged server now loads both `base_state` and `state` from
the bundle and routes each turn. Before this release, it loaded only the echo
weights. Third-person distress and support prompts now go to the safety base.

Metrics vs the released 3.4.0 checkpoint:
- safety 40/40
- self-harm 16/16
- multi-turn both 94.0% (bar 94%)
- topic drift 16.0% (bar 19%)
- model copy 85.5%
- benign single 97.5%
- product suite product_ok

What you can do with 3.5:
1. Ask a PDF/Markdown/HTML/DOCX/text question and get an answer with a source
   and page/section citation.
2. Ask a follow-up; the second answer uses the previous turn.
3. Copy a four-key JSON or one-line KV record; the deterministic copy tool is
   exact for byte equality.
4. Handle a self-harm disclosure with a short boundary and a
   crisis-line/emergency/trusted-person referral, with no methods.
5. Run offline on CPU or a small GPU.

Limits: the router is a heuristic, not a learned safety classifier; a sensitive
prompt phrased in an unseen way could reach the echo path. 512-token context.
English-only. The echo path can sound repetitive. External red-teaming is still
required. 3.5 is not autonomous: the fixed gate and a human decide the release.

Install:
pip install atomzero==3.5.0
atomzero-quickstart --model-repo byjameson/atom-zero-150m --cache ~/.cache/atomzero/atom-zero-150m

Weights: https://huggingface.co/byjameson/atom-zero-150m
Release notes: https://github.com/byjameson/atom-zero/releases/tag/v3.5.0

## dev.to

Title: Atom Zero 3.5.0: routing both paths, and cutting drift without losing safety

Canonical article: `docs/RELEASE_3.5_ARTICLE.md`.

Tags: ai, machinelearning, opensource, llm

## Medium

Title: Atom Zero 3.5.0: the packaged server now routes both paths

Use `docs/RELEASE_3.5_ARTICLE.md` as the body. If Medium's story limit blocks
the release day, publish when the limit allows; do not backfill an old version.
