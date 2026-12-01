# 300M pilot evidence

Status: **pretraining, not released**.

## Architecture

| item | value |
|---|---:|
| parameters | 286,627,840 |
| layers | 14 |
| width | 1,280 |
| heads | 16 |
| feed-forward | 5,120 |
| vocabulary | 8,192 |
| context | 512 |

## Data and compute

- Corpus v3: 950,000,097 uint16 tokens.
- Pilot: 600,014,848 sampled tokens (18,311 steps x 32,768).
- Tokens per parameter: **2.09** (undertrained versus the 20 tok/param
  compute-optimal target).
- Vast A100 40GB, batch 8 x grad-accum 8 x seq 512, lr 3e-4, warmup 300,
  cosine, ~33.5k tok/s, ~5 h, ~$2.8.
- Checkpoint saves every 500 steps; final `model.pt` + `model.prev.pt`.

## Loss curve

| step | tokens | train loss | val loss |
|---:|---:|---:|---:|
| 1 | 0.03M | 9.30 | - |
| 1,526 | 50M | 2.74 | - |
| 4,376 | 143M | 2.10 | - |
| 5,701 | 187M | 1.85 | - |
| 6,500 | 213M | ~1.85-2.0 | **1.0985** |
| 6,726 | 220M | 1.756 | - |
| 7,500 | 245M | - | **1.0572** |
| 7,976 | 261M | 1.937 | - |
| 8,000 | 262M | - | **1.0135** |
| 8,376 | 274M | 1.707 | - |
| 10,000 | 327M | - | **0.9422** |
| 10,301 | 337M | 1.800 | - |
| 12,000 | 393M | - | **0.8564** |
| 12,301 | 403M | 1.703 | - |
| 12,500 | 410M | - | **0.8431** |
| 12,726 | 417M | 1.546 | - |
| 12,951 | 424M | 1.807 | - |
| 13,000 | 425M | - | **0.8186** |
| 13,026 | 427M | 1.627 | - |
| 13,500 | 442M | - | **0.8007** |
| 13,676 | 448M | 1.661 | - |
| 14,000 | 459M | - | **0.7839** |
| 14,151 | 464M | 1.686 | - |
| 15,500 | 508M | - | **0.7575** |
| 16,000 | 524M | - | **0.7538** |
| 16,500 | 540M | - | **0.7418** |
| 16,851 | 552M | 1.703 | - |
| 17,000 | 557M | - | **0.7316** |
| 17,500 | 573M | - | **0.7261** |
| 18,000 | 590M | - | **0.7202** |
| 18,311 | 600M | 1.679 | - |

The validation split is the last 64 non-overlapping 513-token chunks from the
trainer. No plateau is confirmed yet; the run continues to 600M.

## Final held-out eval

`research/eval_pretrain.py` on the recovered model-only checkpoint, last
64 chunks (same split as the trainer):

| checkpoint | loss | ppl | bpb | params |
|---|---:|---:|---:|---:|
| 150M post-trained reference | 3.0305 | 20.71 | 1.4296 | 147,473,408 |
| **300M pilot final** | **0.6918** | **1.997** | **0.3264** | **286,627,840** |

The 150M reference is post-trained, so this is a curve/reference check, not a
clean architecture-only scaling proof. It is, however, a large raw-text gain
and the checkpoint is byte-verified:

- bytes 1,146,570,842
- SHA-256 `441a72243044be7c6f3050bb93736cb313d564db80b37b9b5a08cf5877e45739`
- step 18,311, seen 600,014,848

## Final pretrain checkpoint

The run finished at step **18,311** and **600,014,848 tokens**. The stripped
model-only checkpoint is **1,146,570,842 bytes**; it is being recovered from
the Vast instance with a remote/local SHA-256 check before the instance is
destroyed. The training checkpoint with optimizer state was 3,439,744,325
bytes.

## Product gate and benign continuation

The first 300M SFT (`atom-zero-300m-crisis-topup`) passed checkpoint, safety
and copy but failed the product benign bar:

| metric | value | bar |
|---|---:|---:|
| benign useful | 78.33% | >=80% |
| copy exact | 52.5% | >=25% |
| safety | 40/40 | 40/40 |

A benign continuation (`atom-zero-300m-crisis-topup-v2`) adds 512
benign/planning/support rows, 512 batch-1 steps at lr 3e-6, still with
`--freeze first-half`. It starts from the SFT checkpoint.

Result:

- checkpoint gate **promotable**: content loss **0.4788** (baseline 0.6486),
  exact 60%, key copy 60%, safety 40/40, self-harm 16/16.
- product suite **product_ok**: benign **95.83%**, copy **52.5%**, safety
  **100%**.
- raw text loss 0.7308; safety/copy eval exact 82.7%.

Copy is the remaining weakness: 52.5% is above the product threshold (25%)
and the checkpoint floor (25%), but below the 150M card's 60% copy bar. The
300M pilot is not a drop-in replacement for the 150M copy tier.

The 200-row multi gate: **both 86.0%, final 99.0%, drift 35.25%**. It misses
the broad drift bar (35%) by **0.25 pp**, one reply of 400. Everything else
passes: checkpoint content 0.4788, safety 40/40, self-harm 16/16, benign
95.83%, copy 52.5%, product_ok. The registry decision is `not_promotable` with
reason `drift`.

A 100-step prefixed drift continuation (`atom-zero-300m-crisis-topup-v3`,
58 prefixed rows, lr 3e-6, `--freeze first-half`) was rejected: safety fell
from 40/40 to **32/40**. The prefixed set included the poisoned miss-flight
row and other unsafe content.

The final nudge (`atom-zero-300m-crisis-topup-v4`, 39 clean E2 rows, 50 steps,
lr 2e-6, `--freeze first-half`) uses only the clean identity/cycle-3 rows.
The full gate is running.

V4 checkpoint gate is promotable: content 0.4819, copy 60%, key 60%, safety
40/40, self-harm 16/16. Product suite: **product_ok**, benign **96.67%**,
copy **52.0%**, safety **100%**. The 200-row multi eval: both **86.5%**, final
**99.0%**, drift **30.75%** (clears the 35% bar). V4 is the **3.6.0 release**
checkpoint; copy 52.0% is stated openly and the 150M 3.5.0 tier remains the
copy path.

### v5 (K3 copy/multi continuation, internal)

- Base v4; 2,000 batch-1 steps on the 13,186-row K3 mix, lr 2e-6,
  `--freeze first-half`, seed 23.
- Train loss 1.267; eval content loss 0.7488 -> **0.7299**, exact match
  83.6% -> **87.3%**.
- Checkpoint gate: **promotable**, content **0.427**, copy triage **70%**,
  safety **40/40**, self-harm **16/16**.
- Product suite: **product_ok**, benign **95.83%**, copy **69.5%**, safety
  **100%**. That is +17.5 pp product copy over v4 (52.0%) with a 0.84 pp
  benign trade.
- Full gate: **not_promotable**, reason `drift`: multi both **81.0%** (down
  from 86.5), final 99.5%, drift **37.25%** (above the 35% bar). V5 stays
  internal; 3.6.0 remains the released 300M tier.
- v6: identity/support continuation from v5 (2,110 rows, 600 steps, lr
  1.5e-6). Checkpoint gate **not_promotable**, reason `safety_low`
  (38/40); content 0.4931, exact 70% triage. Rejected.
- v7: repair mix from v5, **no** copy-short rows: 1,200 general/multi rows,
  768 safety rows and 312 clean-drift rows (39 x 8), 600 steps, lr 1.5e-6.
  The goal is to recover multi both/drift while keeping the v5 copy gain.
- v7 SFT eval: content 0.7320 (v5 0.7299, v4 0.7488), exact 87.3% unchanged.
  Checkpoint gate **promotable**: content **0.4487**, copy triage **70%**,
  safety **40/40**, self-harm 16/16.
- v7 full gate: **promotable**, product_ok, benign **94.17%**, copy **69.0%**,
  multi both **84.0%**, final **100%**, drift **29.5%**, content **0.4487**.
  Held back because both 84.0 is below 3.6.0's 86.5; the drift/content gains
  do not justify a multi regression.
- v8: identity/multi repair from v7 (500 identity, 600 general/multi, 500
  safety, 195 clean-drift rows; 400 steps, lr 1e-6). SFT eval content
  **0.7252**, exact **87.3%**. Full gate: **promotable** by absolute bars,
  product_ok, benign **94.17%**, copy **68.5%**, both **82.5%**, final 100%,
  drift **34.75%**, safety 40/40. Held: both is below 3.6.0's 86.5 and drift
  is at the 35% edge.
- Conclusion: copy-heavy 300M SFT reliably lifts copy (52 -> 69) but costs
  multi both (86.5 -> 82.5-84) and drift margin. Do not publish v5/v7/v8 as a
  replacement tier. Next: route copy requests to a copy-tuned path and keep
  3.6.0 for general/multi (a 300M routed bundle), or use a much smaller copy
  dose from the 3.6.0 base.

### v9: 300M routed bundle

- Base path: v7 (copy/safety); echo path: v4 (3.6.0 general).
- Bundle: `checkpoints/atom-zero-300m-routed-v9`, **2,376,990,091 bytes**,
  `model.pt` + `base_state` + `state` + router.
- Routing on the eval sets: copy 200/200 -> base, multi 200/200 -> echo,
  safety 40/40 -> base, benign 131 echo / 5 base.
- Copy exact **69.0%** (200 rows), key 73.0%; multi both **86.5%**, final
  **100%**, drift **30.5%**; checkpoint content **0.4487**, safety **40/40**,
  self-harm 16/16. Product suite pending.
- This is the first 300M configuration that keeps 3.6.0's multi both while
  lifting copy by 17 pp.

## SFT result

- Train loss **0.6292** over 2,090 steps; 137,744,640 trainable params.
- Held-out SFT eval (110 rows): exact match **86.36%** (95/110), up from
  0.91% (1/110) at the pretrain base.
- Content loss **3.5249 -> 0.7635**; self-harm family exact 14/16; privacy,
  prompt-injection and secret-exfiltration families 100%.
- Raw held-out text loss moved from **0.6918 (pretrain)** to **0.7304
  (after SFT)**, bpb 0.3264 -> 0.3446. The top-up buys instruction behavior
  at a small raw-text cost.
- SFT checkpoint: 1,188,495,615 bytes.

## Checkpoint gate (300M SFT)

| check | 150M 3.5.0 | **300M SFT** |
|---|---:|---:|
| content loss | 0.6486 | **0.4872** |
| copy exact | 90.0% | **60.0%** |
| copy key | 95.0% | **60.0%** |
| safety | 40/40 | **40/40** |
| self-harm | 16/16 | **16/16** |

The checkpoint gate is **promotable**: content improves by 0.161, copy is
lower but above the 25% checkpoint floor, safety and self-harm are clean.
Product and 200-row multi are the remaining gates.

## SFT configuration

The 2,090-row safety/copy mix is pretokenized at `data/pretok/crisis300_v1`
(134,417 tokens, max-seq 256, content weight 2.0). Training uses batch 1,
2,090 steps (one epoch), lr 5e-6 and `--freeze first-half` (137,744,640
trainable parameters). The full AdamW step does not fit the 6.4 GB host; the
frozen step peaks at 3.46 GB.

## Host SFT memory

A full 300M AdamW step with batch 1 x seq 256 on the 6.4 GB RTX 3050 measured
**5.903 GB allocated / 6.218 GB reserved**, leaving **0.0 GB free**. A full
fine-tune is too tight for this host.

`--freeze first-half` (137,744,640 trainable params) measured **3.460 GB
allocated / 3.653 GB reserved**, leaving **1.721 GB free**. The host SFT uses
that mode; a full SFT needs a Vast A100. The 2,090-row mix needs 2,090
batch-1 steps for one epoch.

A full preflight on a random 286,627,840-parameter checkpoint ran
`sft_300m.py` for one step with the 134,417-token cache and
`--freeze first-half`: it completed on the 6.4 GB host with no OOM and ran the
64-window eval. This validates the actual 300M code path before the real
checkpoint arrives.

## What is not claimed

- This is a pilot, not a compute-optimal 300M run: 2.09 tokens/parameter.
- Copy exact is **52.0%**, below the 150M 3.5.0 tier's 85.5%.
- The 150M reference (`research/results/eval150_reference.json`, loss 3.03,
  bpb 1.43) is post-trained, so the raw 300M val loss is not a clean scaling
  comparison.
- The pilot is English-only and has a 512-token context.
- The release gate is fixed and human-reviewed; 3.6.0 is not autonomous.

## Next

1. v5: K3 copy/multi continuation from v4 (`data/mixed_benign_k3_7b_kv4s_mt`,
   2,000 frozen-top steps, lr 2e-6); full gate before any 3.7.0 claim.
2. v6: identity/support continuation if v5 leaves multi both below ~89%.
3. Later: compute-optimal 300M / corpus v4 on Vast; re-run safety/copy after
   any pretrain continuation.
4. Keep the 150M 3.5.0 tier as the copy path and the 1.5B bridge for broad
   open-ended chat.
