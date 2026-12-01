# Vast.ai budget policy

Date: 2026-12-01

## Current

- credit: **$9.72** (15:00 local)
- only instance: **63468137** (300M v4), $0.67685/h
- v4 started 12:43 local; remaining ~6.2 h at the last check = **~$4.20**
- expected credit after v4: **~$5.5**

The v4 run is the **last paid pretrain until sponsor credit arrives**. No new
Vast instance is allowed while it runs.

## Rules

1. Before any rental: `python scripts/vastai/budget_check.py --dph <dph>
   --hours <hours> --reserve 1.0`. It must print `"ok": true`.
2. Keep at least **$1.00** reserve for checkpoint download and destroy time.
3. One `atomzero-` instance at a time; destroy immediately after download.
4. If local PC restarts, check `vastai show instances` before doing anything
   else; never leave an idle instance running.
5. Do not launch v6 (or any new pretrain) on credit. v6 needs ~$27.5 for 40.6 h;
   it is **deferred until sponsor credit**.
6. The v6 corpus build and HF upload are free and can continue; the HF upload
   is paused until after the v4 checkpoint download so it does not slow the
   paid instance's download.

## If v4 gate fails

Do **not** spend the remaining credit on a full v5 run. The v4 base checkpoint
is already local; SFT, routing and gate iterations run on the host GPU at no
Vast cost. Only a new pretrain needs Vast, and that waits for sponsor credit.

## Host-only work while waiting

- v4 SFT/routing/gate iterations on the local 6 GB GPU
- 150M self-edit / 63M proxy experiments
- corpus v5/v6 validation and data work
- release engineering, docs, VM tests
- 7B teacher data already generated; no new teacher run without credit

## When sponsor credit arrives

Priority order:

1. **300M @ 6B tokens** (`atom-zero-300m-v6`): ~$27.5, best capability/$.
2. If v6 clearly improves: 600M @ 12B (~$110) or 1B @ 20B (~$300).
3. No 3B+ from-scratch without a much larger, explicit budget.
