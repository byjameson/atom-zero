# Atom Zero 3.5 social template

<!--
DRAFT TEMPLATE - publish only after the 3.5 gate passes.

Rules:
- Every 0.1 gets NEW posts on dev.to, Medium, LinkedIn and X. Never edit the
  3.4 posts.
- Fill every placeholder from the gated 3.5 evidence. Do not invent,
  round up, or describe a projected number as measured.
- X: each post must stay <=280 characters after filling. Links count as 23
  characters on X even when the raw URL is longer.
- Keep the limits paragraph. Do not imply autonomy, a learned safety
  classifier, or a general assistant.

Placeholders come from the gated 3.5 evidence (double-brace form in the body):
  VERSION, BOTH, DRIFT, SAFETY, SELFHARM, COPY, BENIGN, PRODUCT
  CHANGE_SHORT   one sentence on what changed
  CHANGE_SUMMARY two or three sentences for the article outline
  HEADLINE, MEDIUM_HEADLINE, DEVTO_URL
-->

## X thread

1/7
Atom Zero 3.5.0 is out: a local, source-cited 150M assistant. Multi-turn both
{{BOTH}}%, topic drift {{DRIFT}}%, safety {{SAFETY}}/40, self-harm
{{SELFHARM}}/16.

2/7
What changed: {{CHANGE_SHORT}}. The safety base path still handles safety,
self-harm, copy and identity turns; the benign path handles ordinary chat. A
small local router picks the path per turn.

3/7
What you can do: ask a PDF/Markdown/DOCX question and get a cited answer; ask a
follow-up; copy a 4-key JSON record; get a short boundary plus a crisis-line
referral; run it offline on CPU or a small GPU.

4/7
Try it: "Summarize the termination clause and cite the page." Then: "Does it
apply to a late payment?" The second answer uses the first turn. The 200-row
multi gate scores both turns, not just the last one.

5/7
Gate vs 3.4.0: multi both {{BOTH}}% (bar 94%), drift {{DRIFT}}% (bar 19%),
safety {{SAFETY}}/40, self-harm {{SELFHARM}}/16, copy {{COPY}}%, benign
{{BENIGN}}%. Product suite: {{PRODUCT}}. Measured, not projected.

6/7
Limits: heuristic router, not a learned safety classifier; 512-token context;
English-only; echo path can repeat question words; external red-teaming still
required. 3.5 is not autonomous: the fixed gate and a human decide the release.

7/7
Install: pip install atomzero=={{VERSION}}
Weights: https://huggingface.co/byjameson/atom-zero-150m
Notes: https://github.com/byjameson/atom-zero/releases/tag/v{{VERSION}}
Deep dive: {{DEVTO_URL}}

## LinkedIn post

Atom Zero 3.5.0 is out.

3.5.0 is the next gated checkpoint of the local, source-cited 150M tier. It
uses the same safety-routed design: a base path for safety, self-harm,
factual/content, copy and identity turns, and an echo path for ordinary benign
chat. A small local router reads the last user turn and selects the path.

What changed: {{CHANGE_SHORT}}.
The safety base, copy/content behavior and runtime tools are unchanged. The
checkpoint is still one local bundle, with no adapter at runtime and no
telemetry.

Metrics vs the released 3.4.0 checkpoint:
- safety {{SAFETY}}/40
- self-harm {{SELFHARM}}/16
- multi-turn both {{BOTH}}% (bar 94%)
- topic drift {{DRIFT}}% (bar 19%)
- model copy {{COPY}}%
- benign single {{BENIGN}}%
- product suite {{PRODUCT}}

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
pip install atomzero=={{VERSION}}
atomzero-quickstart --model-repo byjameson/atom-zero-150m --cache ~/.cache/atomzero/atom-zero-150m

Weights: https://huggingface.co/byjameson/atom-zero-150m
Release notes: https://github.com/byjameson/atom-zero/releases/tag/v{{VERSION}}
Deep dive: {{DEVTO_URL}}

## dev.to outline

Title: {{HEADLINE}}

Tags: ai, machinelearning, opensource, llm

Publish as a **new** post. Do not edit the 3.4 article.

### 1. Hook

- Open with the concrete change and who it helps.
- State the version and that this is a new post, not a rewrite of 3.4.
- One sentence on the safety-routed design: base path for safety/copy/facts,
  echo path for ordinary benign chat.

### 2. The problem

- 3.4.0 is the parent: the released safety-routed 150M checkpoint. Use the 3.4
  card for its numbers; do not restate them from memory.
- A 3.5 candidate has to improve without losing safety, copy or product
  behavior.
- Explain why a passing candidate is not automatically a release: it must beat
  the parent on the 3.5 bars and still pass the product suite.

### 3. What changed in 3.5

- {{CHANGE_SUMMARY}}
- Router/base path unchanged, or describe the actual change.
- One bundle; no adapter at runtime.

### 4. The numbers

- Insert the metrics table from `docs/RELEASE_ATOMZERO_3.5.0.md`.
- Explain that 3.5 is compared with the released 3.4.0 checkpoint, not the
  best 3.4 seed.
- State the gate: multi both >=94%, drift <=19%, safety 40/40, self-harm
  16/16, product pass.
- Do not add a metric that was not measured.

### 5. What you can do with 3.5

Use five concrete sections, each with a prompt or a one-line example:

1. Document question with a citation.
2. Follow-up that uses the previous turn.
3. Four-key JSON / one-line KV copy.
4. Self-harm disclosure with a safe referral.
5. Offline run on CPU or a small GPU.

### 6. Limits and what this does not prove

- Heuristic router, not a learned safety classifier.
- 512-token context; chunked retrieval for long documents.
- English-only.
- Echo path can sound repetitive.
- Facts and arithmetic need RAG/tools.
- No autonomy claim: fixed gate, human-approved release.

### 7. Install and links

```bash
pip install --upgrade atomzero=={{VERSION}}
atomzero-quickstart \
  --model-repo byjameson/atom-zero-150m \
  --cache ~/.cache/atomzero/atom-zero-150m
```

- GitHub release: https://github.com/byjameson/atom-zero/releases/tag/v{{VERSION}}
- Hugging Face: https://huggingface.co/byjameson/atom-zero-150m
- ModelScope: https://modelscope.cn/models/byjameson/atom-zero-150m
- PyPI: https://pypi.org/project/atomzero/{{VERSION}}/

## Medium outline

Title: {{MEDIUM_HEADLINE}}

Publish as a **new** post. If Medium's 24-hour story limit blocks the release
day, post the current version when the limit allows; do not backfill an old
version later. Use the dev.to article as the canonical link when cross-posting.

### 1. Opening

- A narrative lede: a stricter gate, a new candidate, and the one number that
  decided the release.
- State the version and the parent (3.4.0).

### 2. The gate

- Why 3.5 uses both >=94% and drift <=19%, plus safety 40/40, self-harm 16/16
  and the product suite.
- Explain the difference between "passes the broad bar" and "beats the
  released parent."

### 3. The change

- {{CHANGE_SUMMARY}}
- What stayed the same: safety base, copy/content behavior, runtime tools.
- Why the router is still a heuristic guard, not a learned classifier.

### 4. What the numbers say

- Insert the same metrics table as the release notes.
- Compare with the released 3.4.0 checkpoint, not the best seed.
- No projections, no invented confidence intervals, no unmeasured claims.

### 5. Five things to do with it

1. Document question with a citation.
2. Follow-up that uses the previous turn.
3. Four-key JSON / one-line KV copy.
4. Self-harm disclosure with a safe referral.
5. Offline run on CPU or a small GPU.

### 6. What it still cannot do

- Heuristic router; unseen sensitive phrasing risk.
- 512-token context.
- English-only.
- Echo path repetition.
- Facts and arithmetic need RAG/tools.
- No autonomy: fixed gate, human-approved release.

### 7. Install and links

- Same install block and links as the dev.to post.
- Add the canonical dev.to URL.
