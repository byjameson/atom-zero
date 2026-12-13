# Atom Zero positioning and launch plan

Date: 2026-12-02

## The correction

The document-QA story was a demo, not the destination. The destination is a
self-improving agent that can develop expertise in new domains. The public
story has to lead with that, while keeping the honest current state.

## The vision

**A small model that learns to improve itself, then learns new domains.**

For the 2026-12-02 direction check and the concrete skill-acquisition +
retention demo, see `docs/CONTINUAL_LEARNING_DEMO.md`. The short version:
position as a **local self-evolving AI**, keep the execution-verified
portfolio as the stability mechanism, and prove one new skill on held-out
tasks with teacher/RAG off and old-skill retention reported.

- **Phase 1 — agentic software loop.** The controller reads a task and the
  local code, proposes a patch or a new tool, runs the tests in a disposable
  worktree, reads the failure and retries. Only a passing patch is kept.
- **Phase 2 — skill library.** A verified patch becomes a reusable skill:
  trigger, inputs, code, tests, provenance and a rollback point.
- **Phase 3 — domain tools.** The same loop learns to drive tools in a new
  field. Chemistry is the first concrete target: RDKit, property prediction,
  reaction search and a sandboxed notebook. Drug discovery is a direction,
  not a current claim.
- **Phase 4 — autonomous research.** The agent proposes its own tasks,
  allocates a bounded budget, verifies results and records negative branches.
  Human approval remains on merge, publish and any real-world action.

The 300M routed controller is the current model. The 63M and 150M tiers are
the CPU and low-VRAM steps. The 1.5B bridge is the stronger chat tier.

## What exists today

- A sandboxed worktree runner (`atomzero.sandbox`, `atomzero.agent_runner`).
- A declarative skill library (`atomzero.skills`).
- A self-code audit that produces human-gated patch packets.
- A self-feeding model loop that shipped **4.0.0** and keeps rejected
  candidates in the registry.
- Document QA as one working skill, not the product identity.

## Proof points that belong above the fold

- The self-feeding loop has shipped 4.0.0 and rejected 4.1 in public.
- Every release is gated; negative branches are recorded.
- The sandbox runs a patch and its tests in a disposable worktree with
  credentials removed.
- Document QA is one command and one citation, but it is not the endpoint.
- 4.0.0 numbers: copy 81.0%, content 0.2930, safety 40/40, self-harm 16/16,
  benign 96.67%, multi both 86.5%, final 100%, drift 30.25%.

## What to build first

1. `research/agent_coding_loop.py`: a closed loop that takes a task and a test
   command, asks a pluggable proposer for a patch, applies it in a disposable
   worktree, runs the tests, feeds the failure back, retries, and records the
   verified patch. The proposer can be the local controller or a teacher; the
   interface is the same.
2. A small demo repo with one failing test (for example a buggy `parse_duration`
   function). Run the loop end to end and publish the transcript, including a
   failed attempt if that is what happened.
3. A skill-library entry for the verified patch: trigger, inputs, code, test,
   provenance and rollback point.
4. Keep the document demo as a secondary skill, not the headline.

## Launch sequence

1. **dev.to technical post**: "From a 300M model to a self-improving coding
   loop" — the sandbox, the patch, the test, the failure, the retry, the
   verified result. This is the post engineers share.
2. **X/LinkedIn**: the loop transcript or a 60-second recording. Lead with
   what the agent did, not with a PDF upload.
3. **Show HN**: "Show HN: A small model that fixes failing tests and keeps the
   skill" once the loop works end to end. Link the transcript and the repo.
4. **Hugging Face / ModelScope**: a demo of the coding loop, plus the 300M
   tier. Pin it.
5. **Newsletter outreach**: local-first AI and agent-engineering newsletters;
   offer a short exclusive demo, not a press release.

Reddit's filters remove posts that contain outbound links. Reddit is allowed
only as **link-free text posts**: no URLs, no link shorteners, no disguised
links. Do not use an alternate account to evade a filter. Historical posts
remain recorded, but every new release uses text-only Reddit posts.

## Sponsor offer

Sponsorship has to buy something concrete. Put this on the Sponsors page:

- **$27.5 one-time** — one v6 6B-token pretrain run at current GPU rates.
- **$100/month** — one full coding-loop evaluation cycle (sandbox runs, test
  retries, a public transcript) or one model gate.
- **$500/month** — a week of rented GPU time for agent rollouts, SFT and
  evaluation.
- **$1,000/month** — a month of the combined cadence: two model candidates,
  one coding-loop milestone and one public report.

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

- 1 working coding-loop transcript: failing test -> patch -> pass.
- 100 new GitHub stars.
- 3 real sponsor conversations.
- 1 agent technical post with 1,000+ reads.
- 1 live demo of the 300M tier or the coding loop.

If those do not move, the problem is distribution, not another 0.25% drift.
