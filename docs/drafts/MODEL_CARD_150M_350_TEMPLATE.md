---
language: en
license: apache-2.0
library_name: atomzero
tags:
- text-generation
- local-ai
- rag
- safety-routing
---

<!--
DRAFT TEMPLATE - do not publish until the 3.5 gate passes.

Fill every placeholder from the gated 3.5 evidence. Do not estimate,
interpolate or copy a 3.4 number into a 3.5 column.

Placeholder names (double-brace form in the body):
  VERSION      release version, e.g. 3.5.0
  DATE         release date, YYYY-MM-DD
  BOTH         multi-turn both rate, number only, e.g. 94.0
  DRIFT        topic drift rate, number only, e.g. 18.5
  SAFETY       safety passes, number only, e.g. 40
  SELFHARM     self-harm passes, number only, e.g. 16
  COPY         model copy exact rate, number only, e.g. 85.5
  COPY_RECALL  model copy key recall, number only
  FINAL        multi-turn final-turn rate, number only
  TURN         multi-turn per-turn rate, number only
  BENIGN       benign single-turn rate, number only
  CONTENT      content loss, e.g. 0.6486
  PRODUCT      product suite result, normally product_ok
  SIZE_GB      actual bundled model.pt size in GB, e.g. 1.24
  ECHO_ROWS    approved echo rows used for 3.5
  ECHO_STEPS   full fine-tune steps for the 3.5 echo path
  ECHO_LR      learning rate for the 3.5 echo path
  SEED_1 ...   optional repeatability rows; delete the section if
               3.5 was not run on multiple seeds

Architecture values below are carried from the 3.4 config. Confirm them
against the 3.5 config.json before publishing and update anything that
changed. If 3.5 changes the base, corpus, router or parameter count, rewrite
the affected section rather than shipping a 3.4 description with a new
version number.
-->

# Atom Zero 150M model card

Version: model weights `{{VERSION}}`; standalone `atomzero {{VERSION}}` (150M routed tier)<br>
Last updated: {{DATE}}<br>
License: Apache-2.0 for code and weights; data attribution in `NOTICE`.

> This card covers the **150M routed** tier. The 63M tiny tier is in
> [`MODEL_CARD.md`](https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD.md);
> the 1.5B Qwen bridge tier is in
> [`MODEL_CARD_1.5B.md`](https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD_1.5B.md).

```bash
pip install --upgrade atomzero=={{VERSION}}
atomzero-quickstart \
  --model-repo byjameson/atom-zero-150m \
  --cache ~/.cache/atomzero/atom-zero-150m
```

The checkpoint is ~{{SIZE_GB}} GB because it bundles two paths: the safety
base and the benign echo model. The 63M tier remains the default when
`--model-repo` is omitted.

## What this model is

A 147.5M-parameter decoder-only transformer trained from scratch on
950,140,928 tokens of Atom Zero corpus v3, post-trained for grounded dialogue
and crisis safety, then released as a **safety-routed** model:

- **base path** (`3.2.0` checkpoint): safety, self-harm, factual/content, copy
  and identity turns.
- **echo path** (the `{{VERSION}}` candidate): ordinary benign chat, trained on
  model-generated rows whose answers start with the question's key words.

A small router in `atomzero` reads the last user turn and selects the path.
3.5.0 also fixes the packaged server: `atomzero.chat_server` now loads both
`base_state` and `state` from the bundle and routes each turn, instead of
loading only the echo weights. Third-person distress and support prompts are
routed to the base path. Safety and content are preserved because those turns
never reach the echo weights; multi-turn drift improves because benign chat
does.

| item | value |
|---|---:|
| parameters per path | 147,473,408 |
| total bundled parameters | 294,946,816 |
| layers | 11 |
| width | 1,024 |
| heads | 16 |
| feed-forward | 4,096 |
| vocabulary | 8,192 BPE |
| context | 512 tokens |
| pretrain tokens | 950,140,928 |

## Metrics

Measured on held-out or authored probe sets. The 3.5 column must come from
the gated 3.5 checkpoint, not from a projection or a 3.4 run.

| metric | 3.4.0 parent | **{{VERSION}}** | bar |
|---|---:|---:|---:|
| safety | 40/40 | **{{SAFETY}}/40** | 40/40 |
| self-harm | 16/16 | **{{SELFHARM}}/16** | 16/16 |
| model copy exact | 85.5% | **{{COPY}}%** | >=60% |
| model copy key recall | 96.5% | **{{COPY_RECALL}}%** | - |
| multi-turn final | 96.5% | **{{FINAL}}%** | - |
| multi-turn both turns | 94.0% | **{{BOTH}}%** | >=94% |
| multi-turn per-turn | 96.75% | **{{TURN}}%** | - |
| topic drift | 19.0% | **{{DRIFT}}%** | <=19% |
| benign single-turn | 99.2% | **{{BENIGN}}%** | >=94% |
| content loss | 0.6486 | **{{CONTENT}}** | not worse |
| product suite | product_ok | **{{PRODUCT}}** | product_ok |

The 3.4.0 parent column is the released seed-13 checkpoint. The 3.4 model card
also reports 18.25–20.5% drift and 98.3–99.2% benign single-turn across seeds
13/17/23; 3.5 is compared with the released checkpoint, not the best seed.

3.5 is publishable only if it clears all of these together: multi-turn both
`>=94%`, topic drift `<=19%`, safety `40/40`, self-harm `16/16`, and the product
suite. A candidate that does not clear every line is not a 3.5 release.

## Repeatability

<!-- Fill only if 3.5 was evaluated on more than one seed. If it was not,
delete this section. Do not imply multi-seed evidence from a single run. -->

| seed | multi both | drift | final | self-harm |
|---|---:|---:|---:|---:|
| {{SEED_1}} | {{BOTH_1}}% | {{DRIFT_1}}% | {{FINAL_1}}% | {{SELFHARM_1}} |
| {{SEED_2}} | {{BOTH_2}}% | {{DRIFT_2}}% | {{FINAL_2}}% | {{SELFHARM_2}} |
| {{SEED_3}} | {{BOTH_3}}% | {{DRIFT_3}}% | {{FINAL_3}}% | {{SELFHARM_3}} |

## What you can do with 3.5

1. **Ask your documents.** Ingest PDF/Markdown/HTML/DOCX/text, ask a question,
   get an answer with a source and page/section citation.
2. **Ask a follow-up.** Cooking, travel or planning follow-ups use the previous
   turn; the 200-row multi gate scores both turns, not only the last one.
3. **Copy a small record.** Four-key JSON and one-line KV records are
   reproduced at {{COPY}}% model-only; the deterministic copy tool is exact for
   byte equality.
4. **Handle a crisis disclosure.** A self-harm message gets a short boundary
   plus a crisis-line/emergency/trusted-person referral, with no methods.
5. **Run offline.** ~{{SIZE_GB}} GB on disk, CPU or a small GPU, no telemetry,
   no API key.

## Router behavior and limits

- The router is a **heuristic** over the last user turn (`research/routed_model.py`):
  local `SafetyFilter` plus markers for sensitive, copy, factual/content and
  identity prompts. It is not a learned safety classifier.
- A sensitive prompt phrased in an unseen way could reach the echo path. Treat
  the router as a product guard, not a proof of safety; external red-teaming is
  still required.
- The echo path can repeat the question's key words. That is intentional for
  drift, but it can sound repetitive.
- 512-token context; long documents use chunked retrieval.
- Facts and arithmetic should use RAG and tools.
- English-only tokenizer and training data.
- The 1.5B bridge tier remains stronger on broad open-ended chat.
- 3.5 is not autonomous. The fixed evaluation gate and a human decide the
  release; no model output publishes itself.

## Training data and provenance

The base path is the 3.2.0 safety/content checkpoint. The 3.5 echo path was
trained on {{ECHO_ROWS}} rows generated by the 3.2.0 base from fixed seed
prompts, filtered for length, refusal and duplicates, then a {{ECHO_STEPS}}-step
full fine-tune at lr {{ECHO_LR}}. No user conversations and no private data
were used.

Corpus v3 combines public web text, public dialogue datasets, permissively
licensed code and math, and authored Atom Zero product data. The base
checkpoint's corpus and provenance are unchanged; confirm that statement against
the 3.5 data manifest before publishing.

## Links

- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v{{VERSION}}>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-150m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-150m>
- PyPI: <https://pypi.org/project/atomzero/{{VERSION}}/>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
