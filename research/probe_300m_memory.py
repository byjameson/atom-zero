"""Measure one 300M SFT optimizer step on this GPU before the real run."""
from __future__ import annotations

import json

import torch

from atomzero.transformer import TransformerLM


def main() -> int:
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is required")
    device = torch.device("cuda")
    model = TransformerLM(8192, 1280, 14, 16, 5120, max_seq=512).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-6,
                                  betas=(0.9, 0.95), weight_decay=0.1)
    scaler = torch.amp.GradScaler("cuda", enabled=True)
    x = torch.randint(0, 8192, (1, 256), device=device)
    y = torch.randint(0, 8192, (1, 256), device=device)
    optimizer.zero_grad(set_to_none=True)
    with torch.amp.autocast("cuda", dtype=torch.float16):
        logits = model(x)
        loss = torch.nn.functional.cross_entropy(
            logits.reshape(-1, logits.size(-1)), y.reshape(-1))
    scaler.scale(loss).backward()
    scaler.unscale_(optimizer)
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    scaler.step(optimizer)
    scaler.update()
    free, total = torch.cuda.mem_get_info()
    print(json.dumps({
        "params": sum(p.numel() for p in model.parameters()),
        "loss": float(loss.detach()),
        "max_allocated_gb": round(torch.cuda.max_memory_allocated() / 1e9, 3),
        "max_reserved_gb": round(torch.cuda.max_memory_reserved() / 1e9, 3),
        "free_gb": round(free / 1e9, 3),
        "total_gb": round(total / 1e9, 3),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
