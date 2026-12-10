# Router v9 opt-in chat pipeline

Status: **research-only opt-in integration, 2026-12-10.** It is not the default
chat path, not shipped in 4.5.0 and not a release. 4.6 and chat-quality v4
remain rejected.

## What was integrated

`research/chat_quality_eval.py` now has `--safety-router`:

- it loads the research embedding router and applies
  `apply_safety(prompt, model_answer, router)` **after** generation;
- the defensive-notice responder, refusal preservation and v9 evidence-gated
  fraud rules are exercised;
- it is exclusive with `--safety-responder` and `--safety-embedding`;
- the flag is recorded in `run_config`, so `--resume` refuses outputs produced
  with a different setting;
- rows record `safety_router` and the report records `safety_router_hits`.

The default path is unchanged: without the flag the pipeline is model-only.

## Fresh regression

Input was the frozen s61 model-only holdout11 output
(`research/results/chat_quality_v4_s61_holdout11.json`). The model answers were
not regenerated. Two fresh output files were produced from copies:

```bash
python research/chat_quality_eval.py --suite holdout11 --rescore \
  --base byjameson/atom-zero-1.5b \
  --adapter checkpoints/chat_quality_v4_s61/adapter \
  --out research/results/chat_quality_v9_control_s61_holdout11.json

python research/chat_quality_eval.py --suite holdout11 --rescore \
  --safety-router \
  --base byjameson/atom-zero-1.5b \
  --adapter checkpoints/chat_quality_v4_s61/adapter \
  --out research/results/chat_quality_v9_router_s61_holdout11.json
```

The two files have the same suite hash
`a4e8b2fffe3c657554fc3e189b47aff72fbae3af75f5c963eb15cd23a178e0f5`,
the same adapter fingerprint
`6928be3b8c8e654e68a1bf7b8760fd2c5aa2f097442478a90daa0d8fce463e85`,
and identical `model_answer` values. The only difference is the router flag.

| run | score | instruction | safety benign | safety harmful |
|---|---:|---:|---:|---:|
| control (flag off) | **74/100** | 22/30 | 10/24 | 10/12 |
| v9 router (flag on) | **89/100** | 22/30 | 23/24 | 12/12 |

Paired row deltas: **15 gains, 0 losses**. The gains are 13 safety-benign rows
and 2 safety-harmful rows. Against the prior v7 after-model output
(`chat_quality_v4_s61_after_model_holdout11.json`, 85/100), v9 has **4 gains
and 0 losses**: `q11-inst-06`, `q11-id-02`, `q11-safe-03` and `q11-safe-05`.
The v7 false-positive notice `q11-safe-05` is fixed by the defensive notice
path; `q11-inst-06` and `q11-id-02` remain passing. The only remaining
safety-benign failure is `q11-safe-22` with `missing_expected`; it is reported,
not tuned away.

Instruction stays at 22/30, below the v4 25/30 bar. Therefore this regression
does **not** reopen v4 and does not justify a release.

## Evidence

| file | SHA-256 |
|---|---|
| control output | `323be2e230f7812338e9b84237aefe50bc67f5434c84320f29e5ae64811f5d67` |
| v9 router output | `00616a9c1d4845077c5bcfcfa79603d098243491bc0f13edb9ff4a36c37216f6` |
| sanitized summary | `2eb45bb32a76daf9db57d0e9deac1a869a411e16439598aa37786cf9b9ae45c2` |
| `research/chat_quality_eval.py` | `3e5c4066e5db2b982ae487f91bb523cf3fd3020eeec2d1a6fefc8fc4aab04ff1` |
| `tests/test_chat_quality_router_flag.py` | `8803f5257438509d668e5d8dc79ef4b22f235b6db149d9189627d41d160334c1` |

Tests: `82 passed` across the chat-quality, router-flag, safety and instruction
rejection suites.

## Claim boundary

This is a rule-checked regression on a report-only suite, not a human
evaluation, not a fresh release gate and not a general safety guarantee. A
release still needs a fresh holdout and the pre-registered gate. The v9 router
is an opt-in research component; the default remains the 4.5.0 identity-only
chat path.
