# RESULT: Cava Agent self-maintenance gate v489 - 0/1 FAIL

Status 2026-12-24: v489 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates48`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model added the list/tuple and dict guards, but narrowed `except Exception:` to `except (AttributeError, TypeError, ValueError):`, so a `gaps.list()` raising another exception (RuntimeError in the hidden contract) still escapes; the repair returned an identical body (`edit produced no change`). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `a80bbf1f` (package commit `0f1e6951`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/briefing.py:_pending_gaps:lines:1010:1014`.
  Contract: non-list/tuple `gaps.list()` results (None/str/dict/generator),
  exceptions from `gaps.list()`, objects without `list()`, and non-dict entries
  must safely yield `[]`/filtered pending dicts; valid lists/tuples of pending
  dicts preserved in order; non-pending/missing statuses excluded;
  `build_briefing` with a malformed store returns `pending_gaps: []`,
  `pending_gap_count: 0`.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v489/hidden/test_t1.py` (base 7 passed/5 failed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates48` / `cosmic-wolf-08` (node lunar-wolf-1d,
  94.70.140.195:20100, RTX 4090), SSH port-forward
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 74.3 s (gate 96.6 s); model calls 3, edit steps 2, errors
  `["ValueError: edit produced no change"]`, diff_lines 18.
- Model diff: `except (AttributeError, TypeError, ValueError): return []` +
  `isinstance(items, (list, tuple))` + `isinstance(gap, dict)` guard; narrow
  exception catch leaks RuntimeError from `gaps.list()`.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/briefing.py` (`except
  Exception` preserved); hidden tests placed in new separate file
  `tests/test_briefing_pending_gaps_malformed_store.py`.
- Targeted tests (main, fix sonrası): briefing pattern group **185 passed**;
  combined audit82 targeted group **576 passed in 33.78s**.
- Real-issue tally after v489: **223/464**.

Artifacts: `data/cava_selfmaint_v489/results/`; session summary `tmp/unattended_v488_491.json` (1/4 PASS, wall 397.4 s, stopped_reason `completed`).
