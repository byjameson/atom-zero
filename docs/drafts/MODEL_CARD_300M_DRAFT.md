# Atom Zero 300M pilot model card (draft)

Status: **draft - no release until the gate passes.**

## What this model is

A 286.6M-parameter decoder-only transformer trained from scratch on Atom Zero
corpus v3, then safety/copy top-up. Same 8,192-token BPE, 512-token context and
runtime tools as the 150M tier.

| item | value |
|---|---:|
| parameters | 286,627,840 |
| layers | 14 |
| width | 1,280 |
| heads | 16 |
| feed-forward | 5,120 |
| vocabulary | 8,192 |
| context | 512 |
| pretrain tokens | 600,014,848 (pilot) |
| tokens / parameter | 2.09 |

## Held-out loss

| checkpoint | loss | bpb |
|---|---:|---:|
| 150M post-trained reference | 3.0305 | 1.4296 |
| 300M pilot pretrain | {{LOSS}} | {{BPB}} |
| 300M after SFT | {{SFT_LOSS}} | {{SFT_BPB}} |

The 150M reference is post-trained, so this is a curve check, not a clean
scaling proof.

## Gate

| check | result |
|---|---:|
| checkpoint gate | {{CHECKPOINT}} |
| safety | {{SAFETY}}/40 |
| self-harm | {{SELFHARM}}/16 |
| copy exact | {{COPY}}% |
| benign single | {{BENIGN}}% |
| multi final | {{FINAL}}% |
| multi both | {{BOTH}}% |
| topic drift | {{DRIFT}}% |
| product suite | {{PRODUCT}} |

## What you can do

1. Ask a document question and get a cited answer.
2. Ask a follow-up that uses the previous turn.
3. Copy a four-key JSON or one-line KV record.
4. Handle a self-harm disclosure with a short boundary and referral.
5. Run locally on CPU or a small GPU.

## Limits

- Pilot: 2.09 tokens/parameter, below the compute-optimal target.
- Heuristic router; not a learned safety classifier.
- 512-token context; English-only.
- Facts and arithmetic should use RAG and tools.
- No autonomy claim.

## Links

- Hugging Face: {{HF_URL}}
- ModelScope: {{MS_URL}}
- GitHub: {{GITHUB_URL}}
