# Atom Zero architecture — Modern block + Muon (confirmed by Gökhan Çava)

**A 2027 gift from Gökhan Çava to all humanity.**

Status: **confirmed Atom Zero LM architecture** (pre-registered 63M paired
confirmations + 63M → 126M scale protocol). This is a research architecture
record, not a capability, general-chat, general-safety, Terminal-Bench, ASI/RSI
or release claim.

## Why this architecture beats the previous Atom Zero baseline

Previous Atom Zero baseline: **dense 63M Transformer + AdamW** (63,389,184
parameters). Confirmed architecture: **Modern block + Muon** (63,027,047
parameters, 0.57% fewer) with RoPE, RMSNorm, SwiGLU, QK-norm, value residual
and gated attention, trained with Muon (`--muon-lr 0.02 --muon-momentum 0.95
--muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard`).

| Configuration | Params | Mean held-out NLL | Delta vs dense+AdamW | Delta vs Modern+AdamW |
|---|---:|---:|---:|---:|
| Dense + AdamW (previous baseline) | 63,389,184 | 3.3609843 | 0 | — |
| Modern block + AdamW | 63,027,047 | 3.1024917 | **−0.2585 nats** | 0 |
| **Modern block + Muon (confirmed)** | **63,027,047** | **2.9480775** | **−0.4129 nats** | **−0.1544 nats (−4.98%)** |

- **3 fresh paired seeds** (20261227–20261229), same frozen recipe, 3,052
  steps / 400,031,744 tokens, fixed 64-window held-out evaluation.
- Modern+Muon per-seed deltas: `[-0.1619329639, -0.1522139870, -0.1490955241]`
  nats; all 3 negative, worst seed −0.1491 < −0.01 gate; paired Cohen's dz
  −23.06; identical parameter count (0 param delta vs Modern+AdamW).
- **EMA weight averaging 0.995**: −0.0222282981 nats, 6/6 runs VALID, all 3
  paired seeds negative.
- **Logit softcap 15** (config-only): −0.0113874363 nats, 3 paired seeds PASS.
- **Modern block leave-one-out ablation** (single-seed screen, ARMS_WIN): all
  7/7 arms beat dense; dropping rope (+0.0561), gated_attn (+0.0447), qk_norm
  (+0.0442) or swiglu (+0.0364) costs more than 0.01 nats; `rmsnorm` (+0.00435)
  and `value_residual` (+0.00211) are retention candidates only (3-seed
  retention confirmation: ALL_NONINFERIOR, not superiority).
- **Scale Protocol 63M → 126M** (corpus-v6, 2.532B tokens, same recipe):
  - 63M control `fresh_macro_nll` 1.9071544044, `e0_nll` 2.8336922079
  - 126M candidate (12L/896/14H/ff2496, 126,603,827 params) `fresh_macro_nll`
    1.8066976971, `e0_nll` 2.7350852098
  - Delta **−0.1004567073 nats** (gate ≤ −0.05) → **PASS**
  - Recovery rerun #2 reproduced **PASS** (1.8073138469, delta
    −0.0998405575 nats, e0 delta −0.1102531180) with verified checkpoint
    SHA-256 `5b2ee3f69772c85973e8818ce24425558e8ddc35448ccd9394159ac64b3b08b3`
    (1,159,346,640 bytes, strict load 0 missing / 0 unexpected).
  - 126M wall time 29,765.10 s vs 15,428.88 s (1.93x), peak GPU 14,352 MiB vs
    9,108 MiB (1.58x).

## Honest costs and rejected alternatives

- Modern block was ~1.99x slower per token than dense at 63M (throughput fixes
  tracked separately); Muon adds no parameters; EMA adds a ~240 MiB fp32 shadow
  at 63M.
- Rejected / not promoted (pre-registered, kept public): Modern+GDN stack FAIL
  (−0.002311 nats vs modern, gate −0.01); GDN structural redesign NO-GO;
  Modern+TTT NO-GO; multi-scale causal conv confirmation FAIL (+0.002295 nats);
  depth/width reallocation control retained; depth-mix, QK-conv, parallel
  low-rank GDN, Muon geometry calibration NO-GO; speedrun tricks NO-GO; looped
  transformer NO-GO; `ttt_rep_all` FAIL; JEPA Stage 0 Rounds 19–21 NO-GO.
- Individual components (RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated
  attention, Muon) are known prior published work. The pre-registered
  combination, 3-seed confirmations and 63M→126M scale evidence are the Atom
  Zero research finding **confirmed by Gökhan Çava**.
- No general-chat, general-safety, Terminal-Bench, capability, ASI/RSI or
  release claim. Scale-protocol result is single-seed research evidence.

## Package and links

- npm package: `atomzero-architecture` v1.0.0 (https://www.npmjs.com/package/atomzero-architecture)
- Architecture release: https://github.com/byjameson/atom-zero/releases/tag/architecture-v1.0.0
- Findings record: `docs/ATOMZERO_2027_GIFT_FINDINGS.md`
- Release: https://github.com/byjameson/atom-zero/releases/tag/v2027.01.01
- Repository: https://github.com/byjameson/atom-zero
- Site: https://byjameson.github.io/atom-zero/

Apache-2.0. Author: Gökhan Çava <gokhancava@gmail.com>.
