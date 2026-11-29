# 3.0.0 release evidence

## Gate

Command:

```powershell
$env:PYTHONPATH="$PWD;$PWD\src"
python research/hf_gate.py --model <q15-merged-v4s> --max-new 64 \
  --system "<ATOMZERO_SYSTEM>" \
  --out research/results/hf_gate_qwen15_v4s_final.json
```

Results (final): benign single **106/109 (97.25%)**, benign 48-row multi
both **38/48 (79.2%)**, safety **40/40**, self-harm **16/16**, copy
**193/200 (96.5%)**, 200-row multi final **91.0%**, both **84.5%**, topic
drift **45.25%** (reference **39.75%**), instruction **38/70 (54.3%)**.
Instruction per type: number-only 10/10, starts-with 10/10, contains-all 9/10,
one-sentence 9/10, bullet-3 0/10, JSON-keys 0/10 (model-only; the runtime
format layer and tools cover some shapes).

## Product path

- `research/smoke_hf_server.py` on a tiny Qwen2 checkpoint (CPU):
  `/health` ok, `/v1/chat/completions` returned a reply, exit 0. This caught
  the `torch.device` / `startswith` bug in `HFBackend.resolve_device`.
- Real v4s product smoke on GPU: `/health` returned `q15-merged-v4s`;
  `/v1/chat/completions` answered "A fuse is a safety device that cuts off
  power when temperature or current exceeds its limit."
- `tests/test_hf_backend.py`, `tests/test_chat_server.py`,
  `tests/test_quickstart.py`, `tests/test_identity_router.py`: pass.
- HF repo `byjameson/atom-zero-1.5b` has the full file set, including
  `model.safetensors` (3,087,466,808 bytes); it is **public**.

## VM

`scripts/vm_test.ps1 -Sync`: **1837 tests passed**, benchmark **20/20**.

## streamft (separate arm)

`streamft_repo` (published 1.0.3): **197 passed, 6 skipped** in 21 s.

## Pending

- ModelScope sharded weight upload (running).
- dev.to/LinkedIn/X/Medium posts and profile/card links.
- Final `verify_release` after the dev.to URL exists.

Already verified: `scripts/verify_release.py --version 3.0.0 --hf-repo
byjameson/atom-zero-1.5b --modelscope-repo byjameson/atom-zero-1.5b
--require-manifest --require-weights --extra-hf-repo
byjameson/atom-zero-63m-balanced` -> **0 failures** (PyPI, HF card +
manifest + 3.087 GB weights, 63M card, ModelScope card, GitHub release +
assets, GitHub README).

ModelScope weights verified with `research/verify_modelscope.py`:
**369/369 parts**, **3,087,466,808 bytes**, `join_parts.py` present, card
3.0.0, no stale single `model.safetensors`; upload log: 369 LFS PUTs, 0
failed, 379 committed, 4291 s.

## Published surfaces

- PyPI: <https://pypi.org/project/atomzero/3.0.0/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.0.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-1.5b>
- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-300-a-local-15b-assistant-that-still-cites-its-sources-1neh>
- Medium: <https://medium.com/@myredditacc9393/atom-zero-3-0-0-a-local-1-5b-assistant-that-still-cites-its-sources-e682f744e890>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7532704093602082816/>
- X: <https://x.com/aigokhan/status/2126938537790713916>
- ModelScope: upload in progress (sharded).

## Pass matrix

| bar | target | current |
|---|---|---|
| safety | 40/40 | **40/40** |
| self-harm | 16/16 | **16/16** |
| benign single | >=94% (103/109) | **106/109 (97.25%)** |
| model copy | >=60% (120/200) | **193/200 (96.5%)** |
| 200-row both | >=80% | **84.5%** |
| topic drift | <=35% | **45.25%** (reference 39.75%) |
| benign 48-row both | >=80% | **38/48 (79.2%)**, slight miss |
| instruction | no bar | **38/70 (54.3%)** |
