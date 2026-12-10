# Streamft 1.2.0 — local GPU pilot

> Status update 2026-12-10: the current release is **streamft 1.2.3**
> (fail-soft CPU eval rows and local `.jsonl` datasets; 234 tests). The 1.2.0
> details below are the original pilot record. Install the current pin with
> `pip install streamft==1.2.3`.

Status 2026-12-04 21:10 UTC. The PC had **streamft 0.2.0** because it was
installed from PyPI in an earlier session and never upgraded; there was no
version pin or auto-update. The current release is **1.2.0** (PyPI and GitHub
tag `v1.2.0`). The local environment has been upgraded:

```text
pip install -U streamft==1.2.0
streamft --version        -> streamft 1.2.0
site-packages              -> streamft/ + streamft-1.2.0.dist-info (0.2.0 removed)
```

`requirements-streamft.txt` now pins 1.2.3 for future installs.

## What changed in 1.2.0 that matters here

- `resolve_model` accepts an HF id (`byjameson/atom-zero-1.5b`) as well as a
  local directory.
- `--sft` accepts Dolly-style `instruction`/`context`/`response` rows and
  OpenAI-style `{"messages": [...]}` JSONL; local `.jsonl` files are loaded
  with `load_dataset("json", data_files=...)`.
- `--save DIR --save-every N` and `--resume DIR` store the adapter, AdamW
  state and loss history.
- `streamft fit` still gives the VRAM arithmetic; the 1.5B base fits whole in
  6 GB (~1.7 GB needed) and the RTX 3050 reference measured 0.938 s/step at
  seq 512.

## Pilot command

```text
streamft prepare --model byjameson/atom-zero-1.5b \
  --save-quant checkpoints/az15b_nf4
streamft train --model-dir checkpoints/az15b_nf4 \
  --sft --dataset data/tool_use_sft/train_mbpp41_70.jsonl \
  --steps 100 --seq 512 --save checkpoints/az15b_tool_qlora \
  --save-every 50 --tag az15b_tool_pilot
```

`data/tool_use_sft/train_mbpp41_70.jsonl` is already in the OpenAI
`{"messages": [...]}` shape that 1.2.0 accepts; no conversion is needed.

## Pilot result (2026-12-05 00:40 UTC)

```text
streamft train --model-dir checkpoints/az15b_nf4 --sft \
  --dataset data/tool_use_sft/train_mbpp41_70.jsonl \
  --steps 100 --seq 512 --save checkpoints/az15b_tool_qlora \
  --save-every 50 --tag az15b_tool_pilot
```

- 100/100 steps, wall **171.9 s**, median **1.64 s/step**, peak VRAM **2.06 GB**
- adapter **r=8, alpha=16, attn**, 2,179,072 trainable params (8.8 MB)
- 82 of 130 rows kept; the 48 dropped at seq 512 are **truncation** (measured
  later: 46 fit at 768, 2 at 1024), not a template mismatch
- loss min/median/max **3.5e-5 / 2.6e-4 / 0.99**, final 6.6e-5; many rows are
  already predictable tool JSON, so the low loss is partly memorisation
- `checkpoints/az15b_tool_qlora/adapter.pt` sha256
  `3c599a0dbfcb1fa8cc961c1139a693add098c4fdad1b5e7c6413c5262b662819`
- merged bf16 model `checkpoints/az15b_tool_merged/model.safetensors`
  (3,087,467,144 bytes, sha256 `957ec7e0...ff6d08`)

### Held-out controller probe (`balanced_brackets`)

Same task, same `max_new=512`, only the adapter differs:

| policy | trace | parse errors | patches | tests |
|---|---|---|---|---|
| base `atom-zero-1.5b` | `search` x4 | 4 | 0 | fail |
| + QLoRA pilot | `read_file` x2, then `apply_patch`+`run_tests` x3 | **0** | 3 | fail |

So the pilot does learn the trained protocol (`read_file` before patching,
patch-test loops) on a task it never saw, but it does **not** fix the code:
the generated `balanced_brackets` counts brackets instead of checking nesting,
so `"([)]"` still returns True. The 1.5B tool policy is a tool-call adapter;
patch content in the real eval comes from the separate code model.

### Parser fix

The model emits complete `apply_patch` JSON but escapes single quotes as
`\'`, which is invalid JSON and made every patch unparseable. `parse_tool_call`
now retries after repairing that escape (tests still decide whether a patch is
accepted). `tests/test_structured_controller.py`: **10 passed**.

### Seq sweep and 6-task A/B (2026-12-05 01:10 UTC)

With the real tokenizer, 48/130 rows need more than 512 tokens (46 fit at 768,
2 at 1024). Re-running the pilot at seq 1024 kept **130/130 rows**
(`sft_skipped: 0`, 227.8 s, 1.72 s/step median, 2.20 GB peak, adapter sha256
`04759828...c56b1fb`).

Full 6-task fresh controller probe (`--max-new 512`, no MBPP):

| adapter | rows | valid | clean | patch | passed | protocol |
|---|---|---|---|---|---|---|
| seq 512, 100 steps | 82/130 | 6/6 | 6/6 | 6/6 | **1/6** | 3 tasks loop patch/test to 8 steps |
| seq 1024, 130 steps | 130/130 | 6/6 | 6/6 | 6/6 | 0/6 | `read,read,patch,test,finish` on all 6 |
| seq 1024, 260 steps (resume) | 130/130 | 6/6 | 6/6 | 6/6 | 0/6 | identical 5-step protocol; still `"<complete file>"` (15-byte files) |

The 260-step run (`resumed_from_step: 130`, `sft_skipped: 0`, 456.1 s, adapter
sha256 `1d344e91...5e128e`) produced exactly the same held-out behaviour as the
130-step run: the extra epoch did not replace the copied placeholder with code.
So the failure is the system prompt's literal `"content":"<complete file>"`
example, not undertraining. In the two-model eval the code provider overwrites
that field, so the tool policy can still be useful; a single-model tool+code
adapter needs a different prompt/example or a code model.

Both have 0 parse errors (with the `\'` repair). The seq-1024 adapter is the
cleaner tool policy: the exact 5-step protocol on every task, no loops. But its
patch body is the literal `"<complete file>"` placeholder from the system
prompt (15-byte files), so no test passes. The seq-512 adapter writes real code
and solves `dedupe_preserve`, but repeats patch/test until the step budget in
three tasks.

Conclusion: seq 1024 fixed row coverage and protocol reliability; code content
needs the dedicated code model (as in the two-model eval) or more SFT. The 1.5B
pilot remains a protocol study, not a capability claim.

Streamft 1.2.0+diagnostic (commit `f7acbc5`) now reports why rows are dropped:
`longer_than_seq=48` at seq 512 and 0 at seq 1024, and suggests a larger
`--seq`. `tests/test_streamft_drop_reasons.py` + `test_streamft_105.py`:
**10 passed**.

## Release 1.2.1 (2026-12-05 00:30 UTC)

The diagnostic shipped as **streamft 1.2.1**:

- PyPI: https://pypi.org/project/streamft/1.2.1/ (uploaded 00:25 UTC)
- GitHub: tag `v1.2.1` on `byjameson/stream-finetune`
- Article: https://dev.to/mycute_97b39c4e34027570f9/streamft-121-why-your-sft-rows-are-silently-dropped-57j1

This is a streamft patch release, not an Atom Zero model release and not a
capability claim.

The local 3.1 GB `model.safetensors` download was stalling at the HF CDN, so a
resumable `curl -C -` download is used for the base; `prepare` then runs from
the local directory. The 1.5B adapter (`byjameson/atom-zero-1.5b-tool-use-v1`)
is already downloaded.

Completed locally on 2026-12-04 21:35 UTC:

```text
checkpoints/az15b_base/model.safetensors
  3,087,466,808 bytes, sha256 7a95a670...b0d1baa  (matches the HF LFS object)
streamft prepare --model checkpoints/az15b_base --save-quant checkpoints/az15b_nf4
  [prepare] loaded 28.5s rss=2.19GB
  [prepare] saved checkpoints/az15b_nf4
checkpoints/az15b_nf4/model.safetensors -> 1,143,327,348 bytes (NF4)
```

This pilot is a tool-policy fine-tune, not the 6B pretrain and not a capability
claim.
