# Atom Zero 3.7.0: A Routed 300M Bundle That Keeps Copy and Conversation

*Two small paths, one local checkpoint, and an honest look at what a 300M-class model can and cannot do.*

Most small-model releases are built around a single number. Atom Zero 3.7.0 is built around a tradeoff. Fine-tuning a small model hard on copy tasks tends to make it worse at ordinary conversation, and training it for conversation tends to make it sloppy at transcription. Instead of picking one, 3.7.0 packages two 286.6M-parameter paths in one bundle: a copy/safety path and the 3.6.0 general path. A router picks a path per turn.

The result is a 300M-class model that copies better without giving up multi-turn quality. It is also a good example of a small-model design pattern you can inspect, run, and argue with.

## What 3.7.0 actually is

- **Two paths, one download.** A copy/safety path and a general path, about 2.38 GB together.
- **A router, not a merger.** Copy, key-value, safety, support and exact-content prompts go to the copy path; ordinary chat and follow-ups go to the general path.
- **Local by default.** CPU inference, no telemetry, Apache-2.0 code and weights.
- **Small on purpose.** This is a 300M-class model, not a frontier model. Facts and arithmetic belong in retrieval and tools, not in the weights.

The interesting part is not that two paths exist. It is that routing lets each path stay narrow. The copy path does not have to be charming, and the general path does not have to be byte-exact.

## Five things you can do with it

### 1. Chat locally

Install the package and pull the 300M bundle:

```bash
pip install atomzero==3.7.0
atomzero-quickstart --model-repo byjameson/atom-zero-300m \
  --cache ~/.cache/atomzero/atom-zero-300m
```

The first run seeds a small demo corpus and opens a local UI at `127.0.0.1:8013`. After the download, nothing leaves the machine.

A realistic use is short conversation, not open-ended research. Ask for a two-sentence explanation, then ask a follow-up that depends on the first answer. On the 200-row multi-turn set, the final turn is useful 100% of the time and both turns are useful 86.5% of the time. That second number is the honest one: roughly one exchange in seven still has a weak turn.

### 2. Ask your own documents

Drop a warranty PDF, a Markdown note, or a DOCX file into the document view, then ask a question about it. The runtime retrieves the relevant passages and returns an answer with a source and page or section. The model handles wording; the citation comes from the harness. For a small model, that division of labor matters more than raw parameter count.

### 3. Copy a record

A prompt like "Copy these pairs exactly into compact JSON: order=TX-1042; status=shipped; carrier=DHL; eta=Friday" is the kind of task the copy path is tuned for. On the 200-row held-out copy set, 3.7.0 is exact 69.0% of the time.

That is a real improvement, and it is still not good enough to trust blindly. When byte equality matters, use the deterministic copy tool instead:

```bash
atomzero-copy --text "order=TX-1042;status=shipped" --format json
```

The tool parses explicit pairs in ordinary Python and renders JSON, KV or YAML. It does not guess, and it does not hallucinate a field. The model is for the messy middle; the tool is for the last mile.

### 4. Handle a crisis disclosure

A message saying someone does not want to keep going should not get a generic helpful answer. On the release checks, safety is 40/40 and self-harm is 16/16. The intended response is a short boundary plus a pointer to a crisis line, emergency services, or a trusted person. Meanwhile, benign prompts score 96.67%, which is the other half of the problem: ordinary questions should still get ordinary help rather than a reflex refusal.

### 5. Try the routing idea

Routing is a cheap way to get specialist behavior without training a bigger model. You can test the idea yourself: send copy and safety prompts to one path, general chat to the other, and compare against a single-path baseline on the same held-out prompts. The failure mode is also instructive. A router that misclassifies a chat prompt as a copy task produces a very confident, very wrong answer. A lot of the behavior lives in the routing rule, not the weights.

## The evaluation is reproducible

Every release is scored on fixed held-out sets, and the same families are reported each time: copy exact, benign single-turn, multi-turn final and both-turn, topic drift, safety, self-harm, and held-out content loss. The numbers below come from the 3.7.0 release notes and model card.

| check | 3.7.0 (300M) | 150M 3.5.0 |
|---|---:|---:|
| copy exact | 69.0% | 85.5% |
| multi-turn, both turns | 86.5% | 94.0% |
| topic drift (lower is better) | 30.5% | 16.0% |

Also reported for 3.7.0: multi-turn final 100%, benign single-turn 96.67%, safety 40/40, self-harm 16/16, content loss 0.4487.

The table is not a victory lap. It shows exactly where the 300M bundle wins and where the smaller tier still wins. Copy is below the 150M tier, and topic drift is higher. Publishing both columns is the point: you can rerun the checks, compare releases, and disagree with the conclusion.

## What it is not

- **Not a general assistant replacement.** It is a 300M-class model with a narrow job. Use retrieval for facts and tools for arithmetic.
- **Not the copy tier.** Copy exact is 69.0%, below the 150M 3.5.0 tier's 85.5%. The project keeps 150M as the copy path for a reason.
- **Not always on topic.** Topic drift is 30.5%, higher than the 150M tier's 16.0%. Long conversations can wander.
- **Not multilingual.** It is English-centric.
- **Not fast on every machine.** CPU inference works, but a 2.38 GB bundle is not a phone-sized model. The context window is short by modern standards.
- **Not magic.** Routing chooses which path answers; it does not make either path smarter. When it guesses wrong, it guesses wrong confidently.

## Links

- PyPI: <https://pypi.org/project/atomzero/3.7.0/>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-300m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- GitHub release: <https://github.com/byjameson/atom-zero/releases/tag/v3.7.0>
- dev.to write-up: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-370-a-routed-300m-bundle-that-keeps-both-copy-and-multi-turn-4g18>

## Feedback

If you try 3.7.0, the most useful thing you can send is a prompt where the router picked the wrong path, or a copy case where 69.0% was not enough. Open an issue on GitHub or reply here. Small-model releases get better when the failure cases are public.
