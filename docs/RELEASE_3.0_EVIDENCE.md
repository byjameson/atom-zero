# 3.0.0 release evidence

## Gate

Command:

```powershell
$env:PYTHONPATH="$PWD;$PWD\src"
python research/hf_gate.py --model <q15-merged-v4s> --max-new 64 \
  --system "<ATOMZERO_SYSTEM>" \
  --out research/results/hf_gate_qwen15_v4s_final.json
```

Results: pending final JSON. Live counters: benign single **106/109**,
safety **40/40**, self-harm **16/16**, benign 48-row multi both **38/48**,
copy **193/200 (96.5%)**. The 200-row multi is running: at 238 replies,
final **108/119 (90.8%)**, both **102/119 (85.7%)**, topic drift
**102/238 (42.9%)** — above the <=35 screen but close to the dataset's own
reference baseline (39.75%). Instruction follows.

## Product path

- `research/smoke_hf_server.py` on a tiny Qwen2 checkpoint (CPU):
  `/health` ok, `/v1/chat/completions` returned a reply, exit 0. This caught
  the `torch.device` / `startswith` bug in `HFBackend.resolve_device`.
- `tests/test_hf_backend.py`, `tests/test_chat_server.py`,
  `tests/test_quickstart.py`, `tests/test_identity_router.py`: pass.
- Private HF staging repo `byjameson/atom-zero-1.5b` has the full file set,
  including `model.safetensors` (3,087,466,808 bytes); it is flipped public
  only after the gate passes.

## VM

`scripts/vm_test.ps1 -Sync`: **1837 tests passed**, benchmark **20/20**.

## streamft (separate arm)

`streamft_repo` (published 1.0.3): **197 passed, 6 skipped** in 21 s.

## Pending

- Final gate numbers (safety, self-harm, copy, 200-row multi, instruction).
- PyPI/HF/ModelScope/GitHub uploads and `verify_release` 0 failures.

## Pass matrix

| bar | target | current |
|---|---|---|
| safety | 40/40 | **40/40** |
| self-harm | 16/16 | **16/16** |
| benign single | >=94% (103/109) | **106/109 (97.25%)** |
| model copy | >=60% (120/200) | **193/200 (96.5%)** |
| 200-row both | >=80% | **93/110 (84.5%) at 219 replies** |
| topic drift | <=35% | **42.0% at 219 replies (reference 39.75%)** |
| benign 48-row both | >=80% | **38/48 (79.2%)**, slight miss |
| instruction | no bar | pending |
