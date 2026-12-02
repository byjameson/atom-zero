# Atom Zero positioning and launch plan

Date: 2026-12-02

## The problem with the current story

The project currently leads with architecture and gate numbers: three paths,
286.6M parameters, copy 81.0%, drift 30.25%. Engineers can respect that, but a
new visitor cannot answer three questions in ten seconds:

1. What does this do for me?
2. Why should I care that it is local?
3. How do I try it without reading a 3,000-word model card?

Metrics are proof, not a hook. The hook has to be a job the model does.

## The wedge

**Ask your own documents on your own machine, and get a citation.**

Not "another small LLM". Not "ASI". A bounded, useful, private tool:

- Point it at a PDF, Markdown, HTML, DOCX or text file.
- Ask a question.
- Get an answer with a source and a page/section citation.
- Nothing leaves the laptop. No API key, no telemetry, Apache-2.0.
- When byte-exact copy matters, a deterministic copy tool handles it.

The 63M and 150M tiers make this credible on a CPU. The 300M routed tier is
the quality step-up for a small GPU. The 1.5B bridge is for users who already
have a 6 GB GPU.

## Proof points that belong above the fold

- One command to install; one command to ingest and ask.
- A 60-second demo with a real document and a visible citation.
- Runs offline after the model download.
- Four tiers from 63M to 1.5B; the tiny tier is CPU-first.
- Every release is gated; failures are published too.
- 4.0.0 numbers: copy 81.0%, content 0.2930, safety 40/40, self-harm 16/16,
  benign 96.67%, multi both 86.5%, final 100%, drift 30.25%.

## What to build first

1. `examples/atomzero_demo/app.py`: a small Gradio app with a sample document
   and three questions. One command: `python examples/atomzero_demo/app.py`.
   Use the 63M tier by default; a `--tier 150m` flag for better answers.
2. A 60-second screen recording: install, ingest, ask, citation, offline.
3. A README hero rewrite: one sentence, one demo GIF, one install command.
   Move the architecture and gate tables below "What you can do".
4. A "Try it" section in the model card and the GitHub release notes.

## Launch sequence

1. **Show HN**: "Show HN: A local document assistant that runs on a laptop CPU".
   Link the demo GIF and the GitHub repo. Be present in the comments; answer
   the hard questions about quality and hallucinations.
2. **dev.to technical post**: "Why I built a three-path 300M bundle instead of
   fine-tuning a 7B model" — the router, the gate, the failures. This is the
   post engineers share.
3. **LinkedIn**: the privacy/offline angle for teams that cannot upload
   documents. Short, with the demo GIF.
4. **X**: the 60-second GIF and one number. No metric dumps.
5. **Hugging Face / ModelScope**: a Space/Studio that actually runs the 300M
   tier, not only the 63M demo. Pin it.
6. **Newsletter outreach**: local-first AI and privacy newsletters; offer a
   short exclusive demo, not a press release.

Reddit is listed as unusable in the README because its filters removed posts;
do not spend the launch on it unless a human moderator approves.

## Sponsor offer

Sponsorship has to buy something concrete. Put this on the Sponsors page:

- **$27.5 one-time** — one v6 6B-token pretrain run at current GPU rates.
- **$100/month** — one full candidate gate (safety, copy, content, multi).
- **$500/month** — a week of rented GPU time for SFT and evaluation.
- **$1,000/month** — a month of the release cadence: two candidates, one gate,
  one public report.

Deliverables for sponsors: early access to candidate reports, a sponsor wall in
the release notes, and a monthly roadmap call. Sponsors do not get to weaken
safety gates. Publish that sentence.

## Metrics that matter for traction

Track weekly, not per release:

- GitHub stars and unique clones.
- PyPI downloads for the current version.
- Demo runs and demo-to-install conversion.
- Sponsor page views and sponsor conversations.
- Inbound issues/questions from real users.

Model metrics are already public; do not use them as the only success metric.

## 30-day target

- 100 new GitHub stars.
- 500 demo runs.
- 3 real sponsor conversations.
- 1 technical post with 1,000+ reads.
- 1 live demo of the 300M tier.

If those do not move, the problem is distribution, not another 0.25% drift.
