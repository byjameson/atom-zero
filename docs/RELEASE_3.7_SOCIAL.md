# Atom Zero 3.7.0 social copy

Publish as new posts. Do not edit 3.6 or older posts.

## X thread

1/4
Atom Zero 3.7.0 is out: a routed 300M bundle. Two 286.6M from-scratch paths in one checkpoint: copy/safety and general chat. Copy exact 69.0% (was 52.0%), multi both still 86.5%, safety 40/40.

2/4
The router picks a path per turn: copy/KV, safety and support prompts take the copy path; ordinary chat takes the general path. Multi final is 100%, drift 30.5%, content loss 0.4487. The bundle is ~2.38 GB.

3/4
Honest limit: copy 69.0% is still below the 150M tier's 85.5%. The deterministic copy tool is the byte-exact path; 150M 3.5.0 remains the copy tier. The 300M bundle closes most of the gap without giving up multi-turn quality.

4/4
What you can do: copy a four-key JSON/KV record, ask a cited document question, ask a follow-up, handle a self-harm disclosure, and run fully local with no API key. pip install atomzero==3.7.0
https://github.com/byjameson/atom-zero/releases/tag/v3.7.0

## LinkedIn

Atom Zero 3.7.0 is out: a routed 300M bundle.

Two 286.6M from-scratch paths in one checkpoint: a copy/safety path and a general path. The router picks a path per turn, so copy improves without giving up multi-turn quality.

Gate: safety 40/40, self-harm 16/16, product_ok, benign 96.67%, copy exact 69.0% (3.6.0: 52.0%), multi final 100%, multi both 86.5%, drift 30.5%, content loss 0.4487.

Honest limit: copy 69.0% is still below the 150M tier's 85.5%. The deterministic copy tool remains byte-exact, and 150M 3.5.0 remains the copy tier. The bundle is ~2.38 GB and still only 2.09 tokens/parameter.

What you can do:
1. Copy a four-key JSON/KV record.
2. Ask a PDF/Markdown/DOCX question and get a cited answer.
3. Ask a follow-up that uses the previous turn.
4. Handle a self-harm disclosure with a boundary and referral.
5. Run offline on CPU or a small GPU.

Install: pip install atomzero==3.7.0
Weights: https://huggingface.co/byjameson/atom-zero-300m
Release notes: https://github.com/byjameson/atom-zero/releases/tag/v3.7.0

## dev.to

Title: Atom Zero 3.7.0: a routed 300M bundle that keeps both copy and multi-turn

Canonical article: `docs/RELEASE_3.7_ARTICLE.md`.

Tags: ai, machinelearning, opensource, llm

## Medium

Title: Atom Zero 3.7.0: a routed 300M bundle

Use `docs/RELEASE_3.7_ARTICLE.md` as the body. If Medium's editor auto-save
blocks the story, skip; do not backfill an old version.
