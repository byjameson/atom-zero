# Structured coding controller (research prototype)

Status 2026-12-04: **prototype, not part of 4.2.0.** The tool protocol and the
human-gated packet path work; the 1.5B model's zero-shot tool selection does
not yet work. The measured pipeline uses the model to generate the patch and a
deterministic controller to execute the tools.

## Protocol

The model or policy emits one JSON object per step:

| tool | arguments | purpose |
|---|---|---|
| `read_file` | `path` | read the target or test file |
| `search` | `pattern`, `glob` | find lines across the workspace |
| `apply_patch` | `path`, `content` or `find`/`replace` | write a complete file or one exact replacement |
| `run_tests` | `command` | run the sandboxed tests |
| `finish` | `summary` | stop and report |

The executor rejects absolute paths, `..`, unknown tools and unexpected
arguments. The step budget is bounded (default 8). A failing test is returned
as an observation; the policy may patch and retry, but a test pass is decided
only by the test command.

## Human-gated packet path

1. The controller builds an `agentzero.agent_bridge` packet with
   `requires_human: true`, `auto_start: false` and only the allowed file
   (`buggy.py`) plus the allowlisted check (`pytest:test_buggy.py`).
2. A human must write an approval file containing the packet SHA-256,
   `decision: "approve"` and the approver name.
3. `apply_gated` refuses a missing/tampered approval, prepares an isolated
   `agent_runner` worktree, copies only the allowed files, and runs
   `agent_runner.verify` (scope check + allowlisted pytest gate).
4. It never merges, pushes, tags or publishes. `auto_merged` is always
   `false` in the result.

End-to-end evidence: `research/results/human_gate_e2e.json` — status
`verified`, changed file `buggy.py`, out-of-scope `[]`, gate `1/1` passed,
`auto_merged: false`. Ubuntu VM suite: **2027 passed, 1 skipped**, benchmark
**20/20**.

## Tool-use SFT gate (pre-specified 2026-12-04)

Training set: **130 rows / 26 tasks** from MBPP task IDs **41–70**, built by
`research/build_tool_use_sft.py` (`data/tool_use_sft/train_mbpp41_70.jsonl`).
Each row ends in one JSON tool call and carries real file/test observations.
Training is 4-bit LoRA (`r=16`, alpha 32, seq 768, 200 steps) via
`kaggle/tool_sft/train.ipynb` on a free T4. Evaluation is held out:

- fresh six (`examples/agent_loop_fresh`), never in training;
- MBPP task IDs **11–40**, disjoint from training.

A tool-use sample is **clean** when the task has at least one executed tool
call, the first call is `read_file`, and there are no parse errors. The
controller is not claimed as capable unless:

- fresh: at least **5/6** clean tool tasks;
- MBPP: at least **24/30** clean tool tasks;
- success is reported separately; valid tool calls are the gate, test passes
  are the capability signal.

## Measured results

### Pipeline controller (model patch + deterministic tool sequence)

`read_file` target, `read_file` tests, `apply_patch`, `run_tests`, `finish`:

| split | result | artifact |
|---|---:|---|
| fresh six | **6/6** | `research/results/structured_controller_eval.json` |
| MBPP test 11–40 | **11/30** | same |

The fresh tasks all pass with the v1 adapter. MBPP uses one greedy generation
per task with the generation prompt; it is not pass@k and not a repair loop.

### Tool-use SFT v1 (partial; no capability claim)

Trained from the base on MBPP 41–70, 200 steps, 4-bit LoRA. Training loss
collapsed to 0.0. Held-out evaluation:

| split | success | clean tool tasks | valid calls | first read_file |
|---|---:|---:|---:|---:|
| fresh six | **2/6** | **5/6** | 6/6 | 6/6 |
| MBPP 11–40 | **9/30** | **29/30** | 30/30 | 30/30 |

The pre-specified **valid-call** gate passes (5/6 fresh, 29/30 MBPP), but task
success regressed versus the v1 pipeline (6/6 and 11/30). The adapter learned
the JSON tool format and forgot code quality; this is **not** controller
capability. Artifact: `research/results/structured_hf_eval_tool_sft_v1.json`.
Adapter: private HF `byjameson/atom-zero-1.5b-tool-use-v1` (research artifact,
not a product release).

A second run starts from the v1 code adapter merged into the base, 80 steps at
5e-5, to keep code quality while learning tools. **v2 result:** fresh
**0/6**, MBPP **5/30**; valid calls 6/6 and 30/30; clean 3/6 and 26/30; the
pre-specified gate **fails** (fresh 3 < 5). Starting from the code adapter did
not preserve code quality (`research/results/structured_hf_eval_tool_sft_v2.json`).

Conclusion: LoRA tool-use SFT reliably teaches **the JSON tool protocol** but
overwrites much of the 1.5B model's code behavior. The next design is a
two-model controller (tool-SFT model chooses calls, v1 model supplies the
patch) or a much smaller tool-only adapter.

## Two-model controller (2026-12-04)

`controller_eval --policy two` loads the tool-SFT v1 adapter for tool choice
and the v1 code adapter for `apply_patch` content. The tool model still owns
`read_file`, `run_tests` and `finish`; `Controller.patch_provider` substitutes
the code model's patch only when `apply_patch` is chosen. In v2 the controller
also forces one code-model `apply_patch` if the tool model calls `run_tests`
without having patched anything, so a valid test run cannot happen on the
unmodified bug.

| run | fresh success | MBPP 11–40 | clean fresh | clean MBPP | tasks patched (fresh / MBPP) |
|---|---:|---:|---:|---:|---:|
| v1 | 4/6 | 11/30 | 5/6 | 29/30 | 5/6 · 30/30 |
| v2 (forced patch) | 5/6 | 11/30 | 5/6 | 29/30 | 6/6 · 30/30 |
| **v3 (+ one verified repair)** | **5/6** | **11/30** | **5/6** | **29/30** | **6/6 · 30/30** |

All runs pass the pre-specified tool gate (fresh 5/6, MBPP 29/30). V2/v3
beat tool-SFT alone (2/6, 9/30) and match the v1 code pipeline on MBPP
(11/30), but remain one task short of the pipeline on fresh (5/6 vs 6/6).
Artifacts: `research/results/two_model_eval_v1.json`,
`two_model_eval_v2.json`, `two_model_eval_v3.json`.

V1 failures: `balanced_brackets` never called `apply_patch`; `run_length_encode`
chose `apply_patch` but the code model's patch failed. V2 fixes the first
(`balanced_brackets` now reads, reads, patches, tests, finishes). V3 adds one
automatic repair: after a failed test run, the code model gets the failing
test output and its patch is re-tested (`run_length_encode` trace: read, read,
patch, tests, patch, tests, finish). The repair patch still fails, so v3 does
not improve the score. The remaining gap is code quality on one task, not the
tool protocol or a missing retry. No recursive self-improvement claim.

**V4 (repair channel fix):** the controller originally passed `result["stdout"]`
to the repair prompt, but `run_tests` stores the combined output under
`result["output"]`, so every repair was blind. V4 passes the real pytest
failure text and re-tests the repair. The score is still **5/6 fresh,
11/30 MBPP** (gate passes); `run_length_encode` remains the only fresh
failure. Artifact: `research/results/two_model_eval_v4.json`. This rules out
a blind-repair plumbing bug as the cause.

### Code-adapter ablation (negative)

Tool adapter fixed at tool-SFT v1; the code model is either the v1 portfolio
adapter or the plain 1.5B base:

| code model | fresh | MBPP 11–40 | clean fresh / MBPP |
|---|---:|---:|---:|
| **v1 adapter** | **5/6** | **11/30** | 5/6 · 29/30 |
| base 1.5B, no adapter | 4/6 | 7/30 | 5/6 · 29/30 |

Both pass the tool gate, but removing the code adapter lowers success on
both splits. The v1 portfolio adapter is the stronger code model for the
controller; the earlier clean-30 base advantage does not transfer to this
harness. Artifact: `research/results/two_model_eval_base.json`.

### Verified code-model portfolio (v1 + base + v2)

`research/code_model_portfolio.py` unions the deterministic per-task results
of the v1 adapter, the plain 1.5B base and the v2 adapter; tests decide, so
this is the same as "try v1, then base, then v2 only if the tests fail."

| code model(s) | fresh | MBPP 11–40 |
|---|---:|---:|
| v1 adapter only | 5/6 | 11/30 |
| base only | 4/6 | 7/30 |
| v2 adapter only | 3/6 | 12/30 |
| **v1 → base → v2 on failure** | **5/6** | **18/30** |

Unique MBPP tasks: v1 adds 3 (`mbpp_11`, `mbpp_12`, `mbpp_40`), base adds 2
(`mbpp_14`, `mbpp_20`), v2 adds 4 (`mbpp_16`, `mbpp_22`, `mbpp_32`,
`mbpp_38`). The union is **18/30** vs 11/30 for v1 alone; fresh stays 5/6
because `run_length_encode` is unsolved by all three. The portfolio matches
the earlier clean-split portfolio (~19/30) on the pre-specified MBPP split,
with deterministic models and at most three verified attempts per task.
Artifact: `research/results/two_model_code_portfolio_v2.json`.

### True pass@k on the fresh six

`research/two_model_passk.py` keeps the tool-SFT model greedy and samples the
code model 4 times per task at temperature 0.8; each sample runs the full
controller and the tests decide pass/fail. Unbiased estimator:

| k | pass@k |
|---:|---:|
| 1 | **0.667** |
| 2 | **0.806** |
| 4 | **0.833** |

Per task: `matrix_transpose` 4/4, `roman_to_int` 4/4,
`balanced_brackets` 3/4, `safe_divide` 3/4, `dedupe_preserve` 2/4,
`run_length_encode` **0/4**. The first sampled attempt also solves 5/6.
`run_length_encode` is a genuine code-model wall, not sampling variance or a
tool-selection failure. Artifact: `research/results/two_model_passk_fresh.json`.

### True pass@k on MBPP 11–40

Same protocol, 4 code samples at T=0.8 on the 30 held-out MBPP tasks:

| k | pass@k |
|---:|---:|
| 1 | **0.267** |
| 2 | **0.383** |
| 4 | **0.467** |

At least one of four samples passes **14/30** tasks; **16/30** never pass.
Sampled pass@1 (8/30) is lower than the greedy one-shot eval (11/30), while
best-of-4 reaches 14/30. Verified search buys +3 tasks over one-shot greedy,
but the remaining MBPP gap is code-model capability, not the tool protocol.
Artifact: `research/results/two_model_passk_mbpp.json`.

### Generalization split: MBPP 71–100

One-shot two-model eval on MBPP task IDs 71–100 (30 tasks, disjoint from
the code adapter's portfolio 541–600, the tool-SFT set 41–70 and the
pre-specified eval 11–40):

| split | success | clean tool tasks | gate |
|---|---:|---:|---|
| fresh six | **5/6** | 5/6 | passes |
| MBPP 71–100 | **15/30** | 29/30 | passes |

The 11/30 on 11–40 is split-specific: the controller is roughly 43–50% on
MBPP depending on the split, not a fixed 37%. No pass@k has been run on
71–100 yet. Artifact: `research/results/two_model_eval_mbpp71.json`.

### Zero-shot tool selection (negative)

The 1.5B model with the tool schema does not reliably choose tools. On
`run_length_encode` it repeated the schema examples, then called `run_tests`
seven times without reading or patching. Result: failure after 7 steps
(`research/results/structured_controller_hf_rle.json`). This is the next
capability gap, not a harness failure.

## Commands

```powershell
$env:PYTHONPATH="src;."
$env:HF_HUB_OFFLINE="1"

# scripted protocol check (no model)
python research/structured_controller.py `
  --task-dir examples/agent_loop_fresh/run_length_encode `
  --policy scripted --script tmp/controller_script.json `
  --out research/results/structured_controller_rle.json `
  --packet-out tmp/structured_packet.json

# model patch through the tool pipeline
python research/controller_eval.py `
  --fresh-root examples/agent_loop_fresh --mbpp-count 30 `
  --base byjameson/atom-zero-1.5b --adapter dist/portfolio/adapters/v1 `
  --out research/results/structured_controller_eval.json
```

## Limits

- The 1.5B model is not yet a tool-using controller; the pipeline is a
  scaffold. Calling this recursive self-improvement would be false.
- MBPP 11/30 is one sample per task, not pass@k; the earlier v1 pass@1 was
  13/30 on a different split.
- The human gate is a real approval-file check, but the human UI is still a
  JSON file, not a product workflow.
- The sandbox is the existing Python/process sandbox, not OS-level isolation.
