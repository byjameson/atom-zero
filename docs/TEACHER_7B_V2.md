# 7B teacher generation v2

Date: 2026-12-01

Generated with **Qwen/Qwen2.5-7B-Instruct** on a rented RTX 3090 24GB
(instance 63479190), from the authored 260-prompt set
`data/teacher_benign_7b_v1/prompts_260.jsonl`.

## Result

- requested: **260**
- accepted: **259**
- rejected: **1**
- duplicates: 0
- attempted: 260
- output: `data/teacher_benign_7b_v2/train.jsonl` (84,927 bytes)
- manifest: `data/teacher_benign_7b_v2/manifest.json`
- sha256: `6759e0e51f1cf2c77c25eeee62d6545bedda5829681296a3d58527c9d09a8e39`
- teacher model: `Qwen/Qwen2.5-7B-Instruct`
- batch 4, max-new 96, seed 41
- instance destroyed after download; only the 300M training instance remains.

The rows use the same `user`/`assistant` schema and the same rejection filters as
the authored benign-chat builder. All accepted rows are labelled
`general_knowledge` because the explicit prompt file bypasses the category
pool; the source prompts retain their own `family` metadata in
`prompts_260.jsonl`.

## Next

- Audit relevance/coherence and a safety sample before mixing.
- Use as a small teacher slice in the next SFT mix, not as a replacement for
  the K3 copy/safety data.
- A second 7B run with more prompts is cheap; the model download is the main
  cost, so cache it if we repeat on the same host/instance.
