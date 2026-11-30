# Atom Zero 3.6.0 social copy

Publish as new posts. Do not edit 3.5 or older posts.

## X thread

1/4
Atom Zero 3.6.0 is out: the first 300M from-scratch pilot. 286.6M params,
600M corpus tokens. Gate: safety 40/40, self-harm 16/16, benign 96.67%,
multi both 86.5%, final 99.0%, drift 30.75%, product_ok.

2/4
Held-out raw text: loss 0.6918 / bpb 0.3264 before SFT, 0.7294 / bpb 0.3441
after. The 150M reference is 3.0305 / 1.4296 — a big raw-text gain, though
the pilot is only 2.09 tokens/parameter.

3/4
Honest limit: copy exact is 52.0%, below the 150M tier's 85.5%. The
deterministic copy tool is still the byte-exact path; 150M 3.5.0 remains the
copy tier. The 300M pilot is the new capacity point.

4/4
What you can do: cited document QA, follow-ups, a safe self-harm response,
and a fully local ~1.19 GB run with no API key. Install:
pip install atomzero==3.6.0

## LinkedIn

Atom Zero 3.6.0 is out: the first 300M from-scratch pilot.

286.6M parameters, 14 layers, width 1,280, 8,192 BPE, 512-token context.
600,014,848 corpus-v3 tokens (2.09 tokens/parameter), then safety/copy top-up.

Held-out raw text: 0.6918 loss / 0.3264 bpb before SFT; 0.7294 / 0.3441 after.
The 150M post-trained reference is 3.0305 / 1.4296.

Gate: safety 40/40, self-harm 16/16, product_ok, benign 96.67%, multi final
99.0%, multi both 86.5%, drift 30.75%, content loss 0.4819.

Honest limit: copy exact is 52.0%, below the 150M tier's 85.5%. The
deterministic copy tool remains byte-exact, and 150M 3.5.0 remains the copy
tier. The pilot is also only 2.09 tokens/parameter; a compute-optimal 300M and
corpus v4 are the next step.

What you can do:
1. Ask a PDF/Markdown/DOCX question and get a cited answer.
2. Ask a follow-up that uses the previous turn.
3. Handle a self-harm disclosure with a boundary and referral.
4. Run offline on CPU or a small GPU.

Install: pip install atomzero==3.6.0
Weights: https://huggingface.co/byjameson/atom-zero-300m
Release notes: https://github.com/byjameson/atom-zero/releases/tag/v3.6.0

## dev.to

Title: Atom Zero 3.6.0: a 300M from-scratch pilot that passes the gate

Canonical article: `docs/RELEASE_3.6_ARTICLE.md`.

Tags: ai, machinelearning, opensource, llm

## Medium

Title: Atom Zero 3.6.0: a 300M from-scratch pilot

Use `docs/RELEASE_3.6_ARTICLE.md` as the body. If Medium's story limit blocks
the release day, publish when the limit allows; do not backfill an old version.
