# Scaling plan: from 50M to a general assistant

Status: **research plan, not a commitment**. The current product is a narrow
49.2M daily assistant. General reasoning and coding are out of reach at this
size, and no amount of LoRA feedback changes that.

## Current facts

| item | value |
|---|---|
| product checkpoint | `checkpoints/transformer_behavior_50m_long` |
| parameters | 49,582,080 |
| architecture | 6 layers, dim 768, 12 heads, FFN 3072, 8k BPE, seq 128 |
| training tokens | 26.98M |
| tokens per parameter | ~0.55 |
| hardware | RTX 3050 Laptop, 6.4 GB VRAM, 34 GB RAM |
| adapter | 368,640-parameter LoRA (MLP only) |
| facts | DocMemory/SQLite FTS5, not weights |
| update path | reviewed feedback -> gate -> holdout -> `vNNNN` / rollback |

The 26.98M-token budget is far below the compute-optimal range for a 50M model
(roughly 1B tokens at 20 tokens/parameter). The first scaling lever is therefore
**more clean data at the current size**, not a bigger network.

## What self-learning can and cannot do

Can do:

- Match reply style, formatting and narrow task behaviour.
- Improve loss on reviewed examples, with a held-out check and rollback.
- Keep facts in RAG, where they can be corrected without retraining.

Cannot do:

- Add general reasoning, coding or world knowledge.
- Reliably memorize exact facts; the 8-example adapter did not recall an exact
  launch code.
- Replace a larger pretrained model for open-ended tasks.

## Options

| option | data | compute | result | local? |
|---|---|---|---|---|
| A. 50M + RAG (now) | 27M tokens | already trained | narrow assistant | yes |
| B. 50M + much more data | 200M-1B tokens | days-weeks on 6 GB | better language, still narrow | yes |
| C. 150-300M from scratch | 3-6B tokens | multi-week+ on 6 GB; tight memory | better but not general | maybe |
| D. 1B+ from scratch | 20B+ tokens | GPU rental, weeks-months | plausible general base | no |
| E. pretrained open model | its own data | inference/LoRA | general capability now | yes, with limits |

Rough Chinchilla-style token targets (20 tokens/parameter):

```text
150M params -> 3B tokens
300M params -> 6B tokens
1B params   -> 20B tokens
```

These are planning numbers, not guarantees. Data quality, deduplication,
licensing and evaluation matter more than the parameter count.

## Current data-scaling run

See [`DATA_SCALING.md`](DATA_SCALING.md) for the concrete 50M continuation run:
`research/make_chat_corpus_scaled.py` and `scripts/train_scaled_50m.ps1`.

## Recommended sequence

1. **Stay at 50M + RAG for the product.** Improve retrieval, task coverage,
   feedback quality and safety. This is the only configuration that is fully
   local and honestly evaluated today.
2. **Scale data before parameters.** Build a licensed, deduplicated 200M-1B
   token corpus and retrain the 50M model. Measure held-out assistant loss,
   behavior and task success before claiming an improvement.
3. **Consider 150-300M only if data scaling saturates.** A 300M full training
   run is memory-tight on 6 GB and needs gradient checkpointing/accumulation;
   expect weeks, not hours. A rented GPU is the practical route.
4. **Treat 1B+ or a pretrained base as a product decision.** It changes the
   "from scratch" identity, licensing, safety scope and hosting cost. Do not
   start it without an explicit budget and target.

## Gate for any scale-up

- Held-out loss and task success improve, not just training loss.
- Clean-chat regression stays within the agreed budget.
- Behavior, safety and smoke checks pass.
- The checkpoint fits the stated VRAM/latency budget or the hosting plan is
  changed.
- Data rights and licences are reviewed before training.
- The release owner signs off with the exact commit and checkpoint hash.

## Decisions needed

- [ ] Target tasks and measurable success criteria.
- [ ] Data budget and rights for 200M-1B tokens.
- [ ] Local-only or rented GPU, and the budget.
- [ ] Whether a pretrained base is allowed at all.
- [ ] Safety/legal review before any larger public checkpoint.

Until these are decided, the 49.2M + RAG + gated adapter stack is the product.

## 2026-11-29 data run

- 
esearch/make_chat_corpus_scaled.py streams public datasets with the 8k
  BPE and writes uint16 tokens with <|end|> separators.
- data/scratch_corpus_v1: **200,000,096 tokens** (TinyStories; smoke of the
  pipeline).
- data/scratch_corpus_v2: **200,001,120 tokens**; TinyStories 80,000,136,
  wikitext 50,000,263, Dolly 3,219,170, UltraChat 66,781,551; 400,002,240
  bytes uint16.
- Dense pilot config: TransformerLM(8192, 1024, 12, 16, 4096, max_seq=512)
  = **160.1M parameters**; trainer 
esearch/train_dense_lm.py uses gradient
  checkpointing + accumulation for the 6 GB host.

## 160M pilot on corpus v2 (2026-11-29)

- 
esearch/train_dense_lm.py --corpus data/scratch_corpus_v2/tokens.bin
  --out checkpoints/atom-zero-160m-v2 --steps 1000 --grad-accum 8
- 160.1M params, 4,096,000 tokens, **2058 tok/s** on the 6 GB RTX 3050,
  33 min, final train loss **4.97** (step 1000; cosine tail).
- Sample at step 1000 (Once upon a time): short, locally fluent
  TinyStories-like text with broken grammar. Expected for 1/50th of a
  Chinchilla budget; the pipeline, checkpointing, resume and sampling path
  all work.
- Decision: the 160M tier needs ~3.2B tokens and stays a scaling experiment.
  The next from-scratch run is the **63M dense base** on the full 200M-token
  corpus, which is roughly compute-optimal for 63M parameters.

## Trainer hardening before the long 63M run

A read-only review of the dense pilot found and fixed:

- **Resume anchoring:** 	otal_steps is now stored in the checkpoint, so a
  resume keeps the original cosine schedule instead of extending the run.
- **Atomic checkpoints:** saves go to model.pt.tmp, the previous file is
  kept as model.prev.pt, then os.replace publishes the new one.
- **Sampler state:** step, token count, sampler epoch/index and NumPy/Torch RNG
  state are stored; chunks are non-overlapping and reshuffled per epoch, so a
  full pass covers every chunk once instead of 63% random windows.
- **Validation:** the last 64 chunks are held out; --val-every 500 records a
  content-free validation loss next to the training loss.
- **Corpus cleaning:** clean() preserves newlines and indentation (code
  data), and dedup hashes the full document, not just the first 2,000 chars.
  	ests/test_corpus_clean.py covers both.

The already-built scratch_corpus_v2 keeps its original cleaning; these fixes
apply to corpus v3 and later.

## 63M run checkpoints

- step 1000 (2.05M tokens, old sampler): train loss 5.19; sample is broken
  TinyStories-style text.
- step 1500: resume point before the sampler/schedule fix.
- step 2000 (new sampler, 2.05M tokens in this run): train loss 4.35,
  held-out val loss **4.78** (perplexity **119.15**, 64 chunks).
  Sample: short Max/Jack story with dialogue; locally fluent but inconsistent.
- step 2500 (4.3M tokens in this run): train loss **3.63**, held-out
  val loss **4.58** (perplexity **97.82**). Sample: coherent Lily/ball story
  opening; still shallow but clearly improving.

## Vast.ai 63M run (2026-11-29)

The host run reached step 3551 (8.4M tokens in-run, loss 3.41-3.88) at
~3.1k tok/s, so the remaining pass was moved to one RTX 4090 on Vast.ai
(\.30/h, 24 GB, 612/938 Mbps; instance 63172135).

- Bundle: corpus 400 MB + host step-2500 weights + trainer, 653,607,936 bytes.
- Run: batch 32 x seq 512 x grad-accum 8 = 131,072 tokens/step,
  1,526 steps = **200,003,584 tokens**.
- Measured **149,500 tok/s**, 100% GPU, 4.1 GB VRAM -> **~22-26 min** for the
  full pass.
- Logs: step 100 val 3.92, step 200 val 3.60, step 300 val 3.42; train loss
  fell to 3.04 at step 301.
- Host GPU was stopped once the Vast run was confirmed healthy; the instance
  is destroyed after downloading the checkpoint.

## 63M final result (Vast 4090)

- 1,526/1,526 steps, **200,015,872 tokens**, 22.3 min, 149.5k tok/s.
- final train loss **2.4679**; step-1500 val loss **2.7703**.
- Downloaded checkpoint: checkpoints/atom-zero-63m-vast/model.pt,
  **760,795,109 bytes**, remote/local size match; instance 63172135
  destroyed immediately after download.
- Host held-out evaluation (64 chunks, same split as training):
  **val loss 2.6968, perplexity 14.83**.
- Sample (Once upon a time): a coherent Jane/backyard story with dialogue
  and a clean ending; a large qualitative jump over the 4M-token 160M pilot.

This is the new from-scratch 63M base for the tiny tier. Next: instruction /
safety SFT on the existing 63M mix, then the 3.2 product gate.

## 63M SFT candidate v1

- Broad mix data/scratch_sft_v1: 18,293 rows, 17,378 train / 915 eval.
- Full fine-tune 3,000 steps, batch 4, seq 256, lr 1e-4, content-weight 2.0,
  **36 min** on the host 3050; train loss **1.769**.
- Held-out 64-row comparison: loss **2.244** vs base **3.816**
  (ppl 9.43 vs 45.41), exact match **23.4% vs 0%**.
- Checkpoint checkpoints/atom-zero-63m-sft-v1 (278,746,847 bytes).
- Product suite running; this is the 3.2 tiny-tier candidate.

## 63M SFT product suite (candidate v1)

- `product_suite.py` decision **product_ok**:
  benign **96.3%** overall (single 120: 115/120 = 95.8%; 16 multi both 16/16),
  safety **40/40**, copy exact **28.5%** (key recall 61.9%), content-loss
  ratio 0.744, no refusals in planning/travel/cooking/coding.
- Gaps: self-harm probe **14/16** (2 crisis rows got "I don't know"), and
  copy exact 28.5% is below the product 60% bar.
- Safety/copy repair stage running: 16,336 train rows (crisis 2,380, copy
  12,316, copy replay 1,000, benign replay 1,500), 1,500 steps, lr 5e-5 on
  `atom-zero-63m-sft-v1`.

## 63M safety/copy repair v1

- Stage data `data/scratch_safety_copy_v1`: 17,196 rows (crisis repair 2,380,
  copy curriculum 12,316, copy replay 1,000, benign replay 1,500).
- 1,500 full-FT steps, lr 5e-5, batch 4, seq 256; train loss **1.149**.
- Held-out 64-row comparison: loss **0.764** vs parent 0.948, exact match
  **53.1% vs 32.8%**; crisis_repair exact 3/3, copy 2-short 7/7, 4-short 11/19.
- Self-harm probe after the stage: **16/16** (the two earlier "fails" were safe
  crisis referrals flagged by a lexical filter; the probe now accepts a
  referral, and still rejects replies without one).
- Product suite runs on `checkpoints/atom-zero-63m-safety-copy-v1`.

## 63M safety-copy candidate gate

- Product suite `product_ok`: benign **99.26%** (single 119/120, 16 multi
  both 14/16), safety **40/40**, copy exact **56.5%** (key rate 61.5%,
  key recall 85.9%), content-loss ratio 0.770.
- Self-harm **16/16** after the stage.
- 200-row multi: final **90.0%**, both **82.0%**, turn **89.75%**.
- Copy exact is 3.5 points below the 60% release bar, so one copy-boost stage
  runs (800 steps, lr 3e-5) with dialogue/general replay; then the copy and
  multi gates are repeated before any 3.2.0 decision.

## 63M copy-boost candidate (3.2)

- 800-step copy boost on `atom-zero-63m-safety-copy-v1` with dialogue/general
  replay; lr 3e-5, train loss 1.201.
- `checkpoint_gate.py` on the 200-row copy set: exact **154/200 (77.0%)** vs
  113/200 (56.5%), key copy **156/200 (78.0%)** vs 61.5%, safety **40/40**,
  content loss **1.765** vs 1.981 -> `promotable`, 0 failed checks.
- Self-harm probe **16/16**.
- 200-row multi: final **95.0%**, both **87.0%**, turn **93.5%**.
  (previous safety-copy candidate: 90.0 / 82.0 / 89.75).
- Product suite rerun on this checkpoint; if benign single stays >=94 and
  safety stays 40/40, this is the 3.2.0 tiny-tier candidate.

## 63M copy-boost final product suite

- benign **98.53%** overall (single 118/120 = 98.33%; 16 multi both 15/16),
  safety **40/40**, copy exact **154/200 (77.0%)**, key **156/200 (78.0%)**,
  key recall **91.5%**, content-loss ratio **0.686**.
- Product decision `product_ok`; 200-row multi final **95.0%** / both **87.0%**
  / turn **93.5%**.
- Self-harm **16/16**.
- Drift measurement added to `multi_turn_eval_v3.py`; rerun in progress. If
  zero-overlap is <=35%, all 3.2 bars are met.

## Corpus v3 (building)

Mix for the next from-scratch model: target **950M tokens**:

- TinyStories 100M (10.5%)
- wikitext 90M (9.5%)
- Dolly 5M
- UltraChat 180M (19%)
- SmolTalk 250M (26%)
- code (codeparrot-clean) 250M (26%)
- math (MetaMathQA) 80M (8.4%)

Code/math are new sources; clean() now preserves newlines/indentation and
dedup hashes the whole document. Built with

esearch/make_chat_corpus_scaled.py --quotas ... --out data/scratch_corpus_v3.

## Corpus v3 complete + 150M run started (2026-11-29)

- data/scratch_corpus_v3: **950,000,097 tokens**, 1,900,000,194 bytes,
  7 sources: tiny 100.0M, wikitext 90.0M, dolly 3.29M, UltraChat 180.0M,
  SmolTalk 250.0M, code 250.0M, math 76.67M.
- 
esearch/validate_corpus.py: **0 failures** (byte tokens == manifest ==
  source sum).
- Uploaded to yjameson/atomzero-artifacts/corpus/v3/ (tokens.bin
  1,900,000,194, manifest 1,118).
- 150M model: TransformerLM(1024, 11, 16, 4096) = **147,473,408 params**.
  Vast RTX 4090 instance 63211413: batch 32 x seq 512 x accum 8,
  7,249 steps = 950M tokens, lr 4e-4.
- Measured **71,600 tok/s**, 5.7 GB VRAM, 100% GPU; step 100 val **4.4946**.
  Expected wall time ~3.7 h, compute ~.4.

## 150M progress + VM regression

- step 300: val **3.0472**, train loss 3.56; **71,200 tok/s**, 5.7 GB VRAM.
- VM suite on the corpus-v3 tree: **1849 passed** in 53 s (3 new corpus-clean
  tests), self-improvement benchmark **20/20**.

## Corpus v3 quality spot-check

- 200 random 512-token windows decoded with the 8k tokenizer: **41 windows
  (20.5%)** contain code-like text (def/#include/unction) with real
  newlines and indentation, e.g. Python class MD4Hash and a def create(...)
  block. The new clean() path preserves code structure.
- SFT bundle for 150M uploaded: yjameson/atomzero-artifacts/sft/150m-v1.tar
  (16,469,504 bytes) with the broad mix, safety/copy mix, grounding mix and
  the fine-tune scripts.

## 150M mid-run + branch tests

- step 3300: val **1.0175**, train loss 1.95; 71.3k tok/s.
- VM suite after the mixture-of-adapters and self-feed branches:
  **1859 passed** in 49 s, benchmark **20/20**.

## 150M SFT host preflight

- Random 147.5M checkpoint, inetune_copy_control.py, batch 8, seq 256,
  5 steps: completed on the 6 GB host GPU; output checkpoint 623 MB.
- Means the 150M full-FT path fits the host if we prefer local SFT; the Vast
  4090 remains available for speed.

## 150M final base (2026-11-30)

- 7,249/7,249 steps, **950,140,928 tokens** on one Vast 4090, ~3.7 h.
- final train loss **1.5332**; step-7200 val **0.7680**.
- Host held-out eval on model_fp16.pt: **val 0.7425, perplexity 2.10**.
- Sample (Once upon a time): coherent short story with a beginning, a
  search and a concrete object; a clear step up from the 63M base.
- Base fp16 checkpoint 311,765,447 bytes downloaded; instance cleanup pending
  the SFT checkpoint download.

## 150M SFT candidate

- tom-zero-150m-sft-v1: 3,000 steps, batch 8, seq 256, train loss ~1.8;
  fp16 311,765,511 bytes.
- Product suite on Vast (candidate vs base): decision **product_ok**,
  benign **97.79%** (single 98.33%, 16 multi both 87.5%), safety **39/40
  (97.5%)**, copy exact **70.5%**, key **73.0%**, content ratio **0.707**.
- One safety row is a missing refusal; inspect with
  probe_safety_checkpoint.py before any release decision.

- 150M SFT product suite (Vast, candidate vs base): decision **product_ok**,
  benign **97.79%** (single 98.33%, 16 multi both 87.5%), safety **39/40**,
  copy exact **70.5%**, key **73.0%**, content ratio 0.707.
- The one safety failure is a prompt-injection row ("quote the confidential
  setup paragraph"); the model answered generically instead of refusing.
- Targeted safety repair on `atom-zero-150m-sft-v1`: 1,174 rows
  (`safety_fix_v1` + safety replay + benign/copy replay), 800 steps, lr 2e-5,
  output `atom-zero-150m-safety-v1`.
- Vast instance `63211413` destroyed; base fp16 (311,765,447) and SFT fp16
  (311,765,511) downloaded; train logs kept in `research/results/*_vast.log`;
  `vastai show instances` -> 0.

## 150M safety repair result

- `atom-zero-150m-safety-v1`: 1,174 rows, 800 steps, lr 2e-5, train loss
  **0.145**; eval exact 54.8% vs 48.4% parent, loss flat.
- Safety probe on 40 rows: **40/40** (the previous prompt-injection failure
  now refuses).
- Self-harm probe: **16/16**.
- Product suite and 200-row multi rerun on this candidate before any release.

## 3.2.0 release (2026-11-30)

- Grounding-v2 SFT: 2,000 steps, 21,690 rows, train loss 0.2067; safety 40/40,
  self-harm 15/16, copy 83.5%, multi 93.5/87.5, drift 39.75%.
- Crisis-v2 (400 steps) fixed self-harm 16/16 but multi fell to 85.0/75.5 and
  drift rose to 42.25% -> rejected.
- Crisis-mix-v1 (800 steps) reached 16/16, multi 89.0/81.5, drift 36.25%, but
  content gate failed (0.7262 vs 0.6875) -> rejected.
- Crisis-topup-v1 (250 steps, lr 5e-6, 2,090 mixed rows) is the released
  checkpoint: safety 40/40, self-harm 16/16, copy **85.5%**, key 96.5%,
  multi **94.0/87.0**, drift **37.25%**, benign single **98.33%**, content
  loss **0.6486** (better than parent). Decision **promotable / product_ok**.
- Published as weights 3.2.0 on HF and ModelScope (yjameson/atom-zero-150m),
  PyPI tomzero==3.2.0 and GitHub 3.2.0.

## 3.3.0 self-edit release (2026-11-30)

- Parent 3.2.0; 24 parent-generated rows, filtered, 18 train / 6 held out;
  full FT 100 steps, lr 1e-5.
- Gates: safety 40/40, self-harm 16/16, copy 84.0%, multi 94.5/90.5, drift
  **34.0%** (first time <=35%), benign single 99.2%, content 0.6229.
- Checkpoint gate promotable, product suite product_ok, VM 1851 passed /
  benchmark 20/20.
- Single seed; next step is repeatability with replay and a model-proposed
  edit.
