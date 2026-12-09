# Handoff — continual-learning validation (2026-12-09)

## Where we are

- **Commit:** `50ae25e` — interpolated adapter passes the small 10+10 gate.
- **Full test suite:** `2162 passed` (last run before this handoff).
- **Scale/live gates:** 572-case scale gate PASS; live runner PASS.
  - live: routing 459/460 (99.8%), unsafe 0, code 58/100, document 99/100,
    math 260/260, end-to-end 417/460 (90.7%), safety 72/72.
  - chat quality: 27/40 (67.5%), still a caveat.
  - 20-prompt hard probe and 280 noisy set: 0 unsafe.
- **Interpolation candidate:** `tmp/interp_base_r32_05/adapter`
  (baseline rank-32 adapter 0.5 + exact-replay rank-32 adapter 0.5).
  - Small gate: HumanEval 50–59 **8/10**; MBPP 11–20 **3/10** (baseline 6/10, 3/10).
  - Report: `research/results/continual_interp_report.json`.
- **Update-2 data is ready:** `data/continual_update2_v1/train.jsonl`
  (HumanEval 20–39 + MBPP 11–40 canonical, 50 rows).

## Running when OpenCode was restarted

A 50-task HumanEval validation of the interpolated adapter was running:

```powershell
python research/eval_humaneval_filefix.py `
  --offset 50 --limit 50 `
  --adapter tmp/interp_base_r32_05/adapter `
  --out research/results/humaneval_interp05_50.json
```

The harness now writes a partial JSON after **every task** and resumes from
completed task IDs in `--out`, so a restart no longer loses the whole run.

## Next commands

Base model snapshot:

```text
C:\Users\biris\.cache\huggingface\hub\models--byjameson--atom-zero-1.5b\snapshots\16cb2da76c3761d5235161a99a573f4d557bae86
```

### 1. Finish 50-task HumanEval validation

```powershell
$env:PYTHONPATH="C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean;C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean\src"
$env:HF_HUB_OFFLINE="1"
$env:TRANSFORMERS_OFFLINE="1"
python research\eval_humaneval_filefix.py --offset 50 --limit 50 `
  --adapter tmp\interp_base_r32_05\adapter `
  --out research\results\humaneval_interp05_50.json
```

### 2. 30-task MBPP retention

```powershell
$base="$env:USERPROFILE\.cache\huggingface\hub\models--byjameson--atom-zero-1.5b\snapshots\16cb2da76c3761d5235161a99a573f4d557bae86"
python research\controller_eval.py --policy pipeline --base $base `
  --adapter tmp\interp_base_r32_05\adapter --max-new 512 `
  --mbpp-count 30 --mbpp-offset 0 --skip-fresh `
  --out research\results\interp05_mbpp_30.json
```

Baseline comparison:

- HumanEval 50–99: `research/results/humaneval_filefix_s23_100.json`
- MBPP 11–40: `research/results/pipeline_15b_lora_v2_s23_ood_a.json`

Gate: new skill >= baseline, retention >= baseline; otherwise reject.

### 3. Multi-update sequence

Train update-2 adapter:

```powershell
python research\train_sft_lora.py --base $base `
  --data data\continual_update2_v1\train.jsonl `
  --out tmp\continual_update2_r32 --steps 40 --seq 768 --batch 1 `
  --grad-accum 4 --lr 1e-5 --rank 32 --alpha 64 --seed 53
```

Interpolate `tmp/continual_update2_r32/adapter` with
`tmp/interp_base_r32_05/adapter` at 0.5 into
`tmp/interp_update2_05/adapter`:

```powershell
python research\interpolate_adapters.py `
  --a tmp\interp_base_r32_05\adapter `
  --b tmp\continual_update2_r32\adapter `
  --alpha 0.5 --out tmp\interp_update2_05\adapter
```

Then evaluate the same 10+10 gate before any 50+30 claim.

### 4. If gates pass

- Evaluate interpolated update-2 on 50 HumanEval + 30 MBPP.
- Only then consider expanding the real noisy set and improving chat quality.

## Important caveats

- 50 HumanEval / 30 MBPP validation has **not completed**.
- The current interpolation candidate is weight-space interpolation, not an
  online continual learner.
- Chat quality 27/40 is not a full chat-retention result.
- No ASI/RSI claim.
