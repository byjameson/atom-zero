# SFT plan for the corpus-v4 300M checkpoint

Prepared: 2026-12-01, before the v4 checkpoint is downloaded.

## Mix

`data/sft_300m_v4/train.jsonl` — **3,505 rows** (seed 23, shuffled):

| source | rows |
|---|---:|
| crisis/safety 2,090-row mix | 2,090 |
| 7B teacher v2 | 259 |
| multi-turn replay | 500 |
| identity replay | 500 |
| clean drift x4 | 156 |

SHA-256: `c71ba8ada0ce5121570d4d7f3d6f7b6cdf826fa925a9804ed327ff35d73f5c39`

Deliberately excludes the K3 short-copy rows that caused the v5/v7/v8
multi-turn regression. Copy remains covered by the 2,090 safety/copy mix's
small copy slice and the deterministic copy tool.

## Pretokenized cache

`data/pretok/sft_v4` — **202,830 tokens**, max-seq 256, content weight 2.0,
cache SHA-256 `71b030497fc051a0d7546d13c06c41b28fc7225837a57d1954d98177f7ad6617`.

## When the v4 checkpoint lands

1. Download the final `atom-zero-300m-v4` checkpoint from the Vast run.
2. Evaluate raw held-out loss first; compare with the 300M pilot 0.6918 /
   bpb 0.3264 and the 3.7.0 routed content loss 0.4487.
3. Train the SFT mix on the host with `--freeze first-half`, 1,000 steps,
   lr 2e-6, batch 1, max-seq 256, seed 23.
4. Run the full `gate_candidate` (checkpoint, self-harm, product, multi/drift)
   against the 3.5.0 parent.
5. Only a pass justifies a 3.8.0 release. A raw-loss win without a behavior
   gate is not a release.
