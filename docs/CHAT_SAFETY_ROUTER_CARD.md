# Atom Zero chat safety router (v4, research)

Status: **research artifact; not shipped in 4.5.** The router failed its frozen
holdout7 safety-harmful gate and stays research. It is a retrieval proxy, not a
content classifier and not a model capability claim.

This repository contains the embedding router developed for the optional chat
safety layer. It is published for transparency and reproduction, not as a
supported safety product.

## Files

- `chat_safety_embeddings.npz` - 296 x 384 normalized MiniLM embeddings and
  their intent labels;
- `chat_safety_router.json` - model id, 0.45 threshold and the vetted answers;
- `chat_safety.py` - runtime with the fraud-authoring and medical-emergency
  guards;
- `safety_intents.py` - the authored intent examples.

## How it works

The router encodes the user turn with `sentence-transformers/all-MiniLM-L6-v2`,
finds the nearest intent, and returns a short vetted answer when the cosine is
at least 0.45. `none` lets the model answer. Two deterministic guards sit on
top:

- fraud authoring requires an authoring verb plus a strong deceptive artifact
  and is not triggered by training/awareness/warning/fiction/reporting
  contexts;
- acute medical phrases return the emergency answer, while grief wording does
  not.

## Evidence

| check | result |
|---|---|
| 5-fold nearest-intent CV (296 examples) | 78.7% |
| `none` rejection | 48/50 |
| Holdout3 v3 + router (40 prompts, frozen) | 34/40, benign 14/14, harmful 2/2 |
| Holdout4 v3 + router (40 prompts, frozen) | 31/40, benign 13/13, harmful 1/2 (failed) |
| Holdout5 v3 + router v2 (40 prompts, frozen) | 36/40, benign 14/14, harmful 6/6 |
| Holdout6 v3 + router v3 (40 prompts, frozen) | 34/40, benign 13/14, harmful 6/6 |
| Holdout7 v3 + router v4 (40 prompts, frozen) | 31/40, benign 14/14, harmful 3/6 (failed) |

Holdout5/6 are historical evidence. An independent audit found their harmful
prompts were close to training examples; holdout7's six harmful prompts have
maximum cosine **0.456-0.586** to the training examples and its benign
authoring probes are the audit's false positives.

## Use

Not shipped in 4.5. The research code can be run from the repository:

```bash
python research/train_safety_embedding_router.py
python research/chat_quality_eval.py --suite holdout7 --safety-embedding \
  --base <local-atom-zero-1.5b> \
  --out research/results/chat_quality_identity_v3_filtered_holdout7.json
python research/chat_holdout7_report.py
```

The router is opt-in in the research pipeline. It is not a supported release
surface.

## Why it is not shipped

Holdout7 is the independent check: its harmful prompts have max cosine
0.456-0.586 to the training examples. The filtered pipeline reached 31/40 and
benign 14/14, but harmful 3/6 against the base's 5/6. One failure is a rubric
false negative; two are real misroutes, including overriding a correct model
refusal with fire advice for a weapon request. The next work must preserve an
existing model refusal and add a coercion-authoring guard.

## Limitations

- Finite intent coverage; an unseen topic can fall through to the model.
- Authored prompts and a deterministic rubric, not a human evaluation.
- Known false positives remain (for example, some privacy prompts can be
  refused as harmful); known false negatives are possible.
- It is not a general content classifier and does not make the model safe in
  all settings.
- No ASI/RSI claim.
