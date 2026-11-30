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

## What this validates

- The CLI subcommand path (`streamft prepare`) works, not just `--help`.
- Model loading, NF4 shard writing and config/tokenizer copying work on a
  6 GB card.
- The smoke suite covers the trainer, LoRA and helper modules.

## Not yet validated

- A real `streamft train` step on the quantized shard with the SFT dataset.
- A merge/serve round trip on the adapter.
- The spiking branch.

These are the next Streamft steps after the 300M pilot; the working tree has
uncommitted `streamft/cli.py` and `tests/test_streamft_smoke.py` changes from
the owner, so this validation did not modify or commit them.
