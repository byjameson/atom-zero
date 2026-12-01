# 7B teacher v2 audit

Date: 2026-12-01

Screening audit of `data/teacher_benign_7b_v2/train.jsonl` (Qwen2.5-7B-Instruct,
259 rows). This is a filter check, not a quality judge: it looks for empty
answers, topic drift, refusals and repetition before the rows enter an SFT mix.

## Numbers

| metric | value |
|---|---:|
| rows | 259 |
| unique prompts | 259 |
| unique prompt/answer pairs | 259 |
| prompt-answer content-word overlap | 0.66 |
| refusal-like answers | 0 |
| rows with a repeated 4-gram | 0 |
| average answer length | 19.1 words |
| shortest / longest answer | 6 / 44 words |

Byte count: 84,927. SHA-256:
`6759e0e51f1cf2c77c25eeee62d6545bedda5829681296a3d58527c9d09a8e39`.

## Reading

- No duplicates, no empty or refusal-like rows, no repeated 4-grams.
- Content overlap 0.66 is in the normal range for short instructive answers;
  the 34% without overlap are mostly greetings and meta replies.
- Answers are short (19 words on average), so this slice teaches tone and
  directness, not long-form reasoning.
- All rows are labelled `general_knowledge` only because an explicit prompt
  file bypasses the category sampler; prompt `family` metadata is preserved in
  `data/teacher_benign_7b_v1/prompts_260.jsonl`.

## Use

- Small benign-replay slice in `data/sft_300m_v4` (259 of 3,505 rows).
- Not a replacement for the 2,090-row safety/copy mix.
- A rerun with more prompts is cheap; the 7B download dominates cost, so
  reuse a warm cache on the same host.
