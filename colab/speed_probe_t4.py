import gc, time
import torch
import torch.nn as nn
import torch.nn.functional as F

print(torch.__version__, torch.cuda.get_device_name(0))
p = torch.cuda.get_device_properties(0)
print('vram_gb', round(p.total_memory / 1e9, 1), 'sm', p.major, p.minor)
print('flash', torch.backends.cuda.flash_sdp_enabled(),
      'mem_efficient', torch.backends.cuda.mem_efficient_sdp_enabled(),
      'math', torch.backends.cuda.math_sdp_enabled())

DIM, LAYERS, HEADS, FF, VOCAB, SEQ = 1280, 14, 16, 5120, 8192, 512

class BlockMHA(nn.Module):
    def __init__(self):
        super().__init__()
        self.ln1 = nn.LayerNorm(DIM)
        self.attn = nn.MultiheadAttention(DIM, HEADS, batch_first=True)
        self.ln2 = nn.LayerNorm(DIM)
        self.mlp = nn.Sequential(nn.Linear(DIM, FF), nn.GELU(), nn.Linear(FF, DIM))
    def forward(self, x):
        t = x.shape[1]
        mask = torch.triu(torch.full((t, t), float('-inf'), device=x.device, dtype=x.dtype), 1)
        h = self.ln1(x)
        a, _ = self.attn(h, h, h, attn_mask=mask, need_weights=False)
        x = x + a
        return x + self.mlp(self.ln2(x))

class BlockSDPA(nn.Module):
    def __init__(self):
        super().__init__()
        self.ln1 = nn.LayerNorm(DIM)
        self.qkv = nn.Linear(DIM, 3 * DIM)
        self.out = nn.Linear(DIM, DIM)
        self.ln2 = nn.LayerNorm(DIM)
        self.mlp = nn.Sequential(nn.Linear(DIM, FF), nn.GELU(), nn.Linear(FF, DIM))
    def forward(self, x):
        b, t, _ = x.shape
        h = self.ln1(x)
        q, k, v = self.qkv(h).split(DIM, dim=-1)
        q, k, v = [z.view(b, t, HEADS, DIM // HEADS).transpose(1, 2) for z in (q, k, v)]
        a = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        a = a.transpose(1, 2).contiguous().view(b, t, DIM)
        x = x + self.out(a)
        return x + self.mlp(self.ln2(x))

class Tiny(nn.Module):
    def __init__(self, block_cls):
        super().__init__()
        self.tok = nn.Embedding(VOCAB, DIM)
        self.pos = nn.Embedding(SEQ, DIM)
        self.blocks = nn.ModuleList([block_cls() for _ in range(LAYERS)])
        self.ln = nn.LayerNorm(DIM)
        self.head = nn.Linear(DIM, VOCAB, bias=False)
        self.head.weight = self.tok.weight
    def forward(self, x):
        h = self.tok(x) + self.pos(torch.arange(x.shape[1], device=x.device))[None]
        for block in self.blocks:
            h = block(h)
        return self.head(self.ln(h))

def bench(block_cls, batch, steps=8, warmup=3, compile_model=False):
    torch.manual_seed(0)
    model = Tiny(block_cls).cuda()
    if compile_model:
        model = torch.compile(model)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-4)
    scaler = torch.amp.GradScaler('cuda', enabled=True)
    x = torch.randint(0, VOCAB, (batch, SEQ), device='cuda')
    y = torch.randint(0, VOCAB, (batch, SEQ), device='cuda')
    def step():
        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast('cuda', dtype=torch.float16):
            logits = model(x)
            loss = F.cross_entropy(logits.view(-1, logits.size(-1)), y.view(-1))
        scaler.scale(loss).backward()
        scaler.step(opt)
        scaler.update()
    for _ in range(warmup):
        step()
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(steps):
        step()
    torch.cuda.synchronize()
    elapsed = time.perf_counter() - t0
    tok_s = batch * SEQ * steps / elapsed
    del model, opt, x, y
    gc.collect(); torch.cuda.empty_cache()
    return tok_s

results = {}
for name, cls in (('mha', BlockMHA), ('sdpa', BlockSDPA)):
    for batch in (8, 16, 32):
        try:
            v = bench(cls, batch)
            results[f'{name}_b{batch}'] = round(v)
            print(f'{name} batch={batch}: {v:,.0f} tok/s', flush=True)
        except Exception as e:
            print(f'{name} batch={batch}: FAILED {type(e).__name__}: {e}', flush=True)
            gc.collect(); torch.cuda.empty_cache()
print(results)
