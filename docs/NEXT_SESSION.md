# Next session - Atom Zero 3.1.0 and the from-scratch line

Snapshot: 2026-11-29, **3.1.0 is released** with bridge weights `2.1.0`; the
63M tiny tier keeps weights `1.5.0`. A 63M from-scratch pretraining run on the
balanced 200M-token corpus is in progress.

## Released: 3.1.0 (bridge tier)

- Full gate: benign single **109/109**, benign 48-row multi both **44/48**,
  safety **40/40**, self-harm **16/16**, copy **195/200 (97.5%)**, 200-row
  multi final **98.0%** / both **96.5%**, topic drift **38.25%** (reference
  39.75%), instruction **39/70**.
- PyPI, HF (`byjameson/atom-zero-1.5b`), ModelScope (369 parts), GitHub
  v3.1.0, dev.to, Medium, LinkedIn and X are live.
- `scripts/verify_release.py --version 3.1.0` -> **0 failures** on PyPI, HF
  card/manifest/weights, tiny card, ModelScope card, GitHub release/assets,
  GitHub README and dev.to.
- ModelScope caveat: the first shard upload was interrupted while retrying
  slow parts. `research/ms_repair_parts.py --scan` compares every local part
  hash with the remote blob; `--repair` re-uploads only mismatches. Finish and
  re-run the check before claiming the ModelScope checkpoint is byte-exact.

## Completed: 63M from-scratch pretraining

- `data/scratch_corpus_v2/tokens.bin`: 200,001,120 tokens (TinyStories 80M,
  wikitext 50M, Dolly 3.2M, UltraChat 66.8M).
- `research/train_dense_lm.py --corpus data/scratch_corpus_v2/tokens.bin
  --out checkpoints/atom-zero-63m-v2 --dim 768 --layers 8 --heads 12
  --ff 3072 --steps 48828 --grad-accum 8 --seq 512 --lr 6e-4 --warmup 500`
  = 63.4M params, one pass over 200M tokens, resume-safe (`--resume`).
- Host speed ~3.5k tok/s -> ~16 h. The 160M pilot (`atom-zero-160m-v2`,
  4.1M tokens, loss 4.97) is only a pipeline/scaling datapoint; 160M needs
  ~3.2B tokens and stays a later experiment.

## Next: 3.2 instruction-format repair

- 3.1 model-only instruction is **39/70**; bullet3 **0/10**, json_keys
  **0/10**, unknown **0/10**.
- `research/build_instruction_repair.py` builds
  `data/qwen_instruction_repair_v1` (5,427 rows: 944 new format rows +
  instruction_fix_v2 + safety/copy/dialogue/general replay).
- `research/train_sft_lora.py` is a PEFT QLoRA trainer with prompt masking;
  use `--base <q15-merged-v6> --load-4bit` (or the nf4 dir without the flag),
  `--steps 400 --seq 512 --lr 1e-4 --rank 16`, then
  `research/merge_peft_adapter.py` and the full `hf_gate.py`.
- Do not release 3.2 unless safety 40/40, self-harm 16/16, copy >=195/200,
  200-row final >=98 / both >=96, and instruction clearly above 39/70.

## Rules that still apply

- Tests/gates on the VMware Ubuntu CPU; training on the host GPU.
- Vast.ai only when the host cannot run the job; destroy instances immediately.
- Never publish internal test details, tokens or research branches.
- Each 0.1 gets new posts (never edits) on dev.to, Medium, LinkedIn and X, plus
  HF/PyPI/ModelScope/GitHub updates and profile/title refresh.
- Keep the `v3.0.0` and `v3.1.0` tags fixed; release commits stay on `main`.

## 63M SFT candidate in progress

- data/scratch_sft_v1: 18,293 rows, 95/5 split -> 17,378 train / 915 eval.
  Sources: dialogues_v1 2,800; qwen_sft_v1 10,030; benign_chat_v1 480;
  instruction_fix_v2 383; qwen_crisis_repair_v1 1,600; qwen_copy_v1 1,000;
  mixed_benign_k3_7b_kv4s 2,000.
- Full fine-tune of the 63M base: 
esearch/finetune_copy_control.py,
  3,000 steps, batch 4, seq 256, lr 1e-4, content-weight 2.0.
- Output checkpoints/atom-zero-63m-sft-v1; result
  
esearch/results/sft63_full.json.
- Next: product_suite.py against the raw base, then safety/copy stages if
  the broad SFT is short of the 3.0/3.1 bars.

## 3.2 63M candidate rejected (2026-11-29)

- From-scratch 63M base is done (val 2.6968/ppl 14.83).
- Broad SFT -> safety/copy -> copy boost -> grounding produced a candidate
  with benign 98.3%, safety 40/40, self-harm 16/16, copy 77.0%, multi200
  87.0% both, but **topic drift 49.75-57.5% vs a 35% bar**.
- Decision: keep 3.1.0 public; do not publish the 63M candidate. Full evidence
  in docs/RELEASE_3.2_NEGATIVE.md.
- Next: corpus v3 (less TinyStories, more code/math/dialogue) and a 150M
  from-scratch run; then a stronger 63M grounding pass.

## Repo location recovery (2026-11-30)

The temporary repo under %TEMP%\opencode\atom-zero-clean lost ~668 tracked
files and part of .git/objects (likely a temp-directory cleanup). Recovery:
fresh clone of yjameson/atom-zero at the 3.1.0 release into
C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean, then the
latest research/docs/scripts copied over. Local suite: **1823 passed**.
data/ (corpus v2/v3, SFT mixes) and the 63M base checkpoint were moved here.
Use this directory from now on; do not write into the old temp copy.
