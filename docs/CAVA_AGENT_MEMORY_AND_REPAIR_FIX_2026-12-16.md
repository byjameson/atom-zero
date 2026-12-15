# Region agent memory and repair-selector hardening (2026-12-16)

## v73 endpoint OOM

Gate v73 failed 0/1 because both edit/repair `/generate` requests returned
HTTP 500. `/content/server.log` on the Colab runtime showed:

```
torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 2.08 GiB.
GPU 0 has a total capacity of 14.56 GiB of which 93.81 MiB is free.
```

The model server's 4-bit Qwen2.5-Coder-14B process had cached nearly all T4
memory after earlier sessions (sandbox requests), and the edit prompt for v73
crossed the free-memory threshold during `scaled_dot_product_attention`.

## Server changes (`kaggle/cava_14b_server.py`)

- `_inputs()` tokenizes, and if a prompt exceeds 4096 tokens keeps the first
  3000 and last 1096 tokens (system/issue head + task contract tail) so the
  attention matrix stays bounded.
- `generate()` catches `torch.cuda.OutOfMemoryError`, returns HTTP 503 with a
  clear `CUDA out of memory (prompt_tokens=...)` detail, and always deletes
  inputs/output plus calls `gc.collect()` and `torch.cuda.empty_cache()`.
- The runtime is restarted fresh with
  `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` before the next session.

## Agent changes (`research/cava_function_agent.py`)

1. **Repair selector re-anchor (P0):** after a `replace_region` edit is
   applied, `edit["selector"]` is updated to `lines:<start>:<end>` covering the
   replacement block (`region_line_span`, `_line_region`, `region_source` and
   `replace_region` support `lines:` selectors). A repair round can now re-edit
   the same region even though the original `find:` text was replaced.
2. **Target-function task graph:** `build_graph` now receives
   `target_graph_source(full_text, name, class_name)` (dedented target
   function) instead of the whole module, so graph regions describe the target
   function rather than the module's first function/method.
3. **Prompt budget caps:** issue 1800, plan 1000, tests 2400, file context 4200,
   failing assertions 800, full test error 1200, previous body 2000, helper
   source 2400, graph 1400, task contract 1500 chars. This keeps edit/repair
   prompts well below the T4 memory failure threshold.
4. **Correct previous-body label:** repair prompts now say
   `Previous applied body (tests still fail; improve it)` when the prior edit
   applied, and `Previous rejected body (do not repeat it)` only when the prior
   step raised.
5. The named-helper auto-include from `CAVA_AGENT_HELPER_CONTEXT_FIX_2026-12-16.md`
   is kept (v73 did not exercise it because generation OOMed).

## Tests

Added to `tests/test_region_edit.py`:

- `test_region_lines_selector_supports_repair_reanchoring`
- `test_target_graph_source_and_previous_status_label`
- `test_prompt_block_caps_keep_repair_prompt_compact`

Verification: `python -m pytest tests/test_region_edit.py tests/test_guards.py
tests/test_real_issue_regressions.py tests/test_escalation.py
tests/test_improvement.py -q` -> **290 passed**.


## v76 follow-up: timeout and concurrent-generation OOM

v76's edit request timed out twice at 120 s while the server was still
generating up to 2048 new tokens; the repair request then arrived while that
generation was still running and received HTTP 503 because two generations
competed for the remaining T4 memory.

`kaggle/cava_14b_server.py` now adds:

- `MAX_PROMPT_TOKENS = 3072` with `PROMPT_HEAD_TOKENS = 2048` (2048 head +
  1024 tail) to bound prefill activations.
- `MAX_NEW_TOKENS = 1024`: `/generate` clamps `max_new_tokens` to
  `min(req.max_new, 1024)` so a worst-case generation finishes within the
  120 s client timeout on the T4.
- A module-level `threading.Lock` serializes `/generate` requests so a
  timed-out client request cannot overlap a retry/repair request and trigger
  a concurrent-generation OOM.

The existing `torch.cuda.OutOfMemoryError` -> HTTP 503 mapping and per-request
`gc.collect()` / `torch.cuda.empty_cache()` remain.
