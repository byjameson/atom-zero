# Show HN draft (OBSOLETE — do not publish as-is)

> The 63M hosted demo is retired. This draft is kept only as history; a future
> Show HN must feature the 1.5B/300M tiers and the demo policy.

Title: Show HN: A local document assistant that runs on a laptop CPU

Body:

I built Atom Zero, a small local assistant that answers questions over your own
documents and shows the source. No API key, no telemetry, Apache-2.0.

Try it:

```
pip install atomzero==4.0.0
atomzero-quickstart
```

It downloads a 63M model, seeds a small demo corpus, and opens a local chat.
Ask "What is the launch code?" and it answers with `launch_policy.txt` as the
source. After the download it works offline.

Why this exists: I wanted a document assistant I could run on a normal laptop
without sending files to a provider. The model is not a chatbot that knows
everything; facts live in a local index, and the model handles wording and
behavior. A deterministic copy tool handles byte-exact JSON/KV copy.

The 4.0.0 release is a three-path 300M bundle (286.6M params per path) with
copy exact 81.0%, content loss 0.2930, safety 40/40, benign 96.67%, multi both
86.5%, and topic drift 30.25%. I publish the failures too. The 63M tier is the
CPU-first demo; 150M and 300M are the quality steps.

What I would like feedback on:
- Is the citation useful, or is it noise for a small model?
- Which document type should the demo ingest next: PDF, DOCX or Markdown?
- What would make you trust a local answer enough to use it?

Repo: https://github.com/byjameson/atom-zero
Demo screenshot: docs/assets/atomzero-demo-63m.jpeg
Sponsor (GPU hours): https://github.com/sponsors/byjameson

I will be in the comments. If the model gets something wrong, tell me and I
will add it to the gate.
