# Streamft 1.0.2 validation

Date: 2026-11-30. Host: RTX 3050 Laptop 6 GB, Windows, Python 3.11.

## Environment

`python -m streamft doctor`:

```text
torch 2.13.0+cu126, transformers 5.19.0, bitsandbytes 0.50.2
gpu: NVIDIA GeForce RTX 3050 6GB Laptop GPU | 6.4 GB total, 5.4 GB free
capability: (8, 6) | sdpa: True
```

## Tests

`python -m pytest tests/test_streamft_smoke.py -q`:

```text
16 passed in 10.79s
```

## NF4 prepare path

```powershell
python -m streamft prepare `
  --model models/Qwen2.5-0.5B `
  --save-quant checkpoints/streamft-q05
```

Result:

```text
[prepare] loaded 14.4s rss=1.38GB
[prepare] saved checkpoints/streamft-q05 rss=1.4GB
```

`checkpoints/streamft-q05/model.safetensors` is **436.2 MB** (down from the
~1 GB bf16 checkpoint), plus config/tokenizer. The source model's `config.json`
still carries `dtype: bfloat16`; the quantized shard is NF4.

## Real SFT step

```powershell
python -m streamft train `
  --model-dir checkpoints/streamft-q05 `
  --sft --steps 1 --seq 128 --train_size 4 --eval_size 2 `
  --dataset databricks/databricks-dolly-15k
```

Result:

```text
[auto] strategy=gpu-full  gpu=NVIDIA GeForce RTX 3050 6GB Laptop GPU
[auto] model=0.5GB  block=8MB  layers=24
[auto] blocks_on_gpu=24 (0.18GB)  head_on_gpu=False  loss_chunk=64
[load] skeleton+shared 23.6s keys=1130 rss=1.23GB
[trainer] layers=24 lora_params=1.08M tied=True rss=1.23GB
[eval] before loss=2.7067
[autotune] step 1: peak 0.84GB
[eval] after loss=2.6900 (delta -0.0167)
peak_gb_max=0.841, step_s_med=2.296, wall_s=11.4
```

This is a real forward/backward/optimizer step on the NF4 shard with LoRA,
not a help-text or import test.

## Saved adapter and merge

A 2-step run saved `checkpoints/streamft-q05-adapter`:

```text
adapter.pt          4.18 MB
adapter_config.json
peak_gb_max=0.956, step_s_med=2.542, wall_s=11.9
```

Merge:

```powershell
python -m streamft merge `
  --model models/Qwen2.5-0.5B `
  --adapter checkpoints/streamft-q05-adapter `
  --out checkpoints/streamft-q05-merged
```

Result: `checkpoints/streamft-q05-merged/model.safetensors` **942.3 MB**
(fp16), plus config/tokenizer. The merge command printed the llama.cpp
quantization path for a GGUF conversion but did not run it.

## What this validates

- The CLI subcommand path (`streamft prepare`, `train`, `merge`) works.
- Model loading, NF4 shard writing and config/tokenizer copying work on a
  6 GB card.
- A real SFT step, LoRA update and before/after eval run on the quantized
  shard.
- Adapter save and merge round trip work.
- The smoke suite covers the trainer, LoRA and helper modules.

## Not yet validated

- The spiking branch.
- A serve/verify request against the merged model.
- A long multi-step run (the 2-step run is a smoke, not a quality result).

These are the next Streamft steps after the 300M pilot; the working tree has
uncommitted `streamft/cli.py` and `tests/test_streamft_smoke.py` changes from
the owner, so this validation did not modify or commit them.
