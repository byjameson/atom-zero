# Seed-61 holdout11 Kaggle evaluation

Free-GPU path for the final chat-quality v4 seed. The base model is public; the
adapter is mounted from the private Kaggle dataset
`gkhanava/atom-zero-chat-v4-s61`.

## 1. Upload the final adapter

After `checkpoints/chat_quality_v4_s61/train_log.jsonl` reaches step 600:

```powershell
Copy-Item checkpoints\chat_quality_v4_s61\adapter\adapter_config.json tmp\kaggle_s61_dataset\
Copy-Item checkpoints\chat_quality_v4_s61\adapter\adapter_model.safetensors tmp\kaggle_s61_dataset\
kaggle datasets version -p (Resolve-Path tmp\kaggle_s61_dataset).Path -m "seed 61 final adapter"
```

## 2. Run the kernel

```powershell
kaggle kernels push -p kaggle\chat_v4_s61_eval
kaggle kernels status gkhanava/atom-zero-chat-v4-s61-eval
```

The kernel runs both evaluations on the 100-prompt holdout11 suite and writes:

- `chat_quality_v4_s61_holdout11.json`
- `chat_quality_v4_s61_after_model_holdout11.json`

## 3. Download the results

```powershell
kaggle kernels output gkhanava/atom-zero-chat-v4-s61-eval -p tmp\kaggle_s61_out
```

Copy the two JSON files into `research/results/`, then run the official gate:

```powershell
python research\chat_holdout11_report.py
```

## Fallback

If Kaggle cannot start a GPU session, use the Vast runner:

```powershell
python scripts\launch_vast_46.py --seeds s61-eval `
  --job-script vast/run_chat_eval_s61.sh `
  --status-repo byjameson/atom-zero-chat-quality-v4-results
```

Do not run both paths at the same time.
