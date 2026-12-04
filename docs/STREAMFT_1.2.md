# Streamft 1.2.0 — local GPU pilot

Status 2026-12-04 21:10 UTC. The PC had **streamft 0.2.0** because it was
installed from PyPI in an earlier session and never upgraded; there was no
version pin or auto-update. The current release is **1.2.0** (PyPI and GitHub
tag `v1.2.0`). The local environment has been upgraded:

```text
pip install -U streamft==1.2.0
streamft --version        -> streamft 1.2.0
site-packages              -> streamft/ + streamft-1.2.0.dist-info (0.2.0 removed)
```

`requirements-streamft.txt` pins 1.2.0 for future installs.

## What changed in 1.2.0 that matters here

- `resolve_model` accepts an HF id (`byjameson/atom-zero-1.5b`) as well as a
  local directory.
- `--sft` accepts Dolly-style `instruction`/`context`/`response` rows and
  OpenAI-style `{"messages": [...]}` JSONL; local `.jsonl` files are loaded
  with `load_dataset("json", data_files=...)`.
- `--save DIR --save-every N` and `--resume DIR` store the adapter, AdamW
  state and loss history.
- `streamft fit` still gives the VRAM arithmetic; the 1.5B base fits whole in
  6 GB (~1.7 GB needed) and the RTX 3050 reference measured 0.938 s/step at
  seq 512.

## Pilot command

```text
streamft prepare --model byjameson/atom-zero-1.5b \
  --save-quant checkpoints/az15b_nf4
streamft train --model-dir checkpoints/az15b_nf4 \
  --sft --dataset data/tool_use_sft/train_mbpp41_70.jsonl \
  --steps 100 --seq 512 --save checkpoints/az15b_tool_qlora \
  --save-every 50 --tag az15b_tool_pilot
```

`data/tool_use_sft/train_mbpp41_70.jsonl` is already in the OpenAI
`{"messages": [...]}` shape that 1.2.0 accepts; no conversion is needed.

The local 3.1 GB `model.safetensors` download was stalling at the HF CDN, so a
resumable `curl -C -` download is used for the base; `prepare` then runs from
the local directory. The 1.5B adapter (`byjameson/atom-zero-1.5b-tool-use-v1`)
is already downloaded.

This pilot is a tool-policy fine-tune, not the 6B pretrain and not a capability
claim.
