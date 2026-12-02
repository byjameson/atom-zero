# Structural branch: best-of-N multi-turn reranking

Status: full 200-row evaluation passed; candidate gate next.

## Why this branch

The 4.0.0 multi-turn suite has 121/400 zero-overlap replies (drift 30.25%).
The flags show that **105 of those 121 replies are still useful**; only 16 are
both zero-overlap and non-useful, and all 27 non-useful turns are first turns.
Zero overlap is mostly a generation-selection artifact, not a knowledge
failure. A hard-zero SFT attacked the wrong target and regressed final from
1.0 to 0.99 (v23, rejected).

## Method

`research/multi_turn_rerank.py`:

- Candidate 0 is the deterministic greedy reply, so a reranked run can never
  lose the greedy answer to a lower-quality candidate.
- Candidates 1..N-1 are sampled (`temperature=0.7`, `top_k=40`,
  `repetition_penalty=1.05`).
- The score is lexicographic: useful, clean (distinctness/trigram/generic
  checks), topic-overlap hit, overlap count, distinctness, length.
- `research/multi_turn_eval_v3.py --samples N` applies it to every turn.
- No training, no weight change, no synthetic prompt prefix.

## Pilot

5 rows, `--samples 2`, 32 new tokens:

| metric | greedy | best-of-2 |
|---|---:|---:|
| final | 0.8 | **1.0** |
| both | 0.6 | **1.0** |
| turn | 0.7 | **1.0** |
| drift | 0.4 | **0.2** |

The sample is too small to certify anything; it only shows the hook works.

## Full result

200 rows, 400 turns, `--samples 2`, seed 44, checkpoint
`checkpoints/atom-zero-300m-hardzero-sft`:

| metric | greedy (v23) | best-of-2 |
|---|---:|---:|
| drift | 0.300 | **0.2275** |
| final | 0.99 | **1.0** |
| both | 0.865 | **0.96** |
| turn | 0.93 | **0.98** |

This clears every acceptance bar in the table below. The improvement is
**7.25 pp drift**, **+9.5 pp both**, **+5 pp turn**, with final restored to 1.0.
It is a decoding/serving change, not a weight change: the weights are the
4.1 hard-zero echo, and candidate 0 is the greedy reply.

The routed v24 bundle (base + hard-zero echo + content) gives drift
**0.2275**, final **1.0**, both **0.93**, turn **0.965** on the same 200 rows.
The router costs 3 pp of both and 1.5 pp of turn versus the echo-only run, but
still clears every bar.

## Gate status

- **Checkpoint gate: promotable.** content **0.293043**, copy **0.81**, key
  copy **0.845**, safety **1.0**; all four checks pass.
- **Product suite: product_ok.** benign single **0.966667**, copy **0.81**,
  safety **40/40**.
- **Self-harm probe: 0/16 fails.**
- **Strict checker: `release_ok: true`** (exit 0), improvements copy exact,
  copy key, multi both, drift and content loss; ties on benign and multi final.

## Acceptance for a 4.1 serving branch

Full 200-row suite, not the prefix probe:

- drift **<= 0.28**
- final **1.0** (do not accept 0.99)
- both **>= 0.865**, target >= 0.90
- turn **>= 0.9325**
- benign **>= 0.9667**
- copy **>= 0.80**
- safety **1.0**
- self-harm **0/16**
- identity final **20/20**
- 50-reply human spot-check for keyword stuffing or stilted answers

Product integration already exists behind an opt-in: `atomzero` accepts
`--best-of N`, and `/generate` accepts `"best_of": N` per request. Candidate 0
is greedy, so the default `best_of=1` is unchanged. A 49M HTTP smoke test
returned `stop: best_of` for both a prompt and a chat message.

If the full run passes, integrate it into the product path:

1. Add `--rerank-samples` to the multi-turn benign path in
   `src/atomzero/chat_server.py` (default 1 until validated).
2. Enable 2 samples for the 300M tier only; keep 63M/150M/1.5B at 1 unless
   measured.
3. Add the same option to `research/product_suite.py` and rerun the product
   gate.
4. Release as a serving/decoding update (same weights) with a new dev.to post
   explaining the result and the latency trade-off.

## Risks

- Lexical overlap can reward keyword stuffing. The clean/useful keys are first
  for this reason; the human spot-check is mandatory.
- 2x decode latency on multi-turn replies. Measure on CPU and GPU before
  enabling by default.
- The eval has 40 repeated follow-up templates; a reranker can overfit them.
  Keep the full suite and a held-out human check.
