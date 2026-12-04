"""A100 throughput probe for the 300M Atom Zero LM.

Runs the exact `atomzero.transformer.TransformerLM` used by the 6B trainer on
Modal's A100, with the same seq/batch/optimizer shape, and reports tokens/s
and peak VRAM.  This does not touch the live ModelScope run; it only measures
whether Modal can add useful capacity for the remaining 6B tokens.
"""
from __future__ import annotations

import modal

app = modal.App("atom-zero-6b-probe")

image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch==2.5.1", "numpy")
    .add_local_dir("src/atomzero", remote_path="/root/atomzero")
)

CONFIG = dict(vocab=8192, dim=1280, layers=14, heads=16, ff=5120, seq=512)


@app.function(image=image, gpu="A100", timeout=1800)
def bench(steps: int = 10) -> dict:
    import json
    import sys
    import time

    import torch
    import torch.nn.functional as F

    sys.path.insert(0, "/root")
    from atomzero.transformer import TransformerLM

    torch.backends.cuda.matmul.allow_tf32 = True
    results = []
    for causal_sdpa in (False, True):
        for batch in (32, 64, 128, 256):
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            model = TransformerLM(
                CONFIG["vocab"], CONFIG["dim"], CONFIG["layers"],
                CONFIG["heads"], CONFIG["ff"], max_seq=CONFIG["seq"],
                causal_sdpa=causal_sdpa).cuda()
            opt = torch.optim.AdamW(model.parameters(), lr=3e-4)
            scaler = torch.amp.GradScaler("cuda")
            x = torch.randint(0, CONFIG["vocab"],
                              (batch, CONFIG["seq"]), device="cuda")
            y = torch.randint(0, CONFIG["vocab"],
                              (batch, CONFIG["seq"]), device="cuda")

            def step() -> float:
                with torch.amp.autocast("cuda", dtype=torch.float16):
                    logits = model(x)
                    loss = F.cross_entropy(
                        logits.reshape(-1, logits.size(-1)), y.reshape(-1))
                scaler.scale(loss).backward()
                scaler.step(opt)
                scaler.update()
                opt.zero_grad(set_to_none=True)
                return float(loss.detach())

            try:
                for _ in range(2):
                    step()
                torch.cuda.synchronize()
                start = time.time()
                loss = 0.0
                for _ in range(steps):
                    loss = step()
                torch.cuda.synchronize()
                elapsed = time.time() - start
                results.append({
                    "causal_sdpa": causal_sdpa,
                    "batch": batch,
                    "tokens_per_step": batch * CONFIG["seq"],
                    "tok_s": round(steps * batch * CONFIG["seq"] / elapsed, 1),
                    "peak_vram_gb": round(
                        torch.cuda.max_memory_allocated() / 2**30, 2),
                    "loss": round(loss, 4),
                })
            except torch.cuda.OutOfMemoryError:
                results.append({
                    "causal_sdpa": causal_sdpa, "batch": batch,
                    "error": "cuda_oom"})
            finally:
                del model, opt, scaler, x, y
                torch.cuda.empty_cache()
    print(json.dumps(results, indent=2))
    return {"gpu": torch.cuda.get_device_name(0), "results": results}


@app.local_entrypoint()
def main(steps: int = 10):
    print(bench.remote(steps=steps))
