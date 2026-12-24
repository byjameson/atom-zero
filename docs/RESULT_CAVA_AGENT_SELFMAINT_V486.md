# RESULT: Cava Agent self-maintenance gate v486 - 0/1 FAIL

Status 2026-12-24: v486 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates47`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit only widened `except ValueError:` to `except (ValueError, TypeError):`, leaving dict tags leaking keys and bytes/bytearray tags rendering integer byte codes; hidden tests failed and the repair attempts produced invalid syntax region blocks (`ValueError: region block does not parse: invalid syntax (<unknown>, line 1)` twice). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `a3062f86` (package commit `e1daa2e7`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/chat_human.py:_task_label:lines:133:136`.
  Contract: malformed tags (non-iterable/bool/object/dict/bytes/bytearray)
  must yield plain labels with no tags suffix; valid list/comma string/None/
  empty tags, invalid-element fallback, due/priority formatting and other
  fields stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v486/hidden/test_t1.py` (base 5 failed/5 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates47` / `gentle-hawk-ae` (node eager-hawk-2d,
  105.30.48.146:20010, RTX 4090), SSH port-forward
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 104.5 s (session wall 127.8 s); model calls 4, edit steps 2,
  errors `["ValueError: region block does not parse: invalid syntax (<unknown>, line 1)", "ValueError: region block does not parse: invalid syntax (<unknown>, line 1)"]`,
  diff_lines 13.
- Model diff: `except ValueError:` -> `except (ValueError, TypeError):`; no
  dict/bytes guard.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/chat_human.py`
  (guard dict/bytes/bytearray -> [] and catch (TypeError, ValueError)); hidden
  tests placed in new separate file
  `tests/test_chat_human_task_label_malformed_tags.py`.
- Targeted tests (main, fix sonrası): chat_human pattern group **118 passed**
  (combined audit81 targeted group 417 passed in 29.00s).
- Real-issue tally after v486: **223/461**.

Artifacts: `data/cava_selfmaint_v486/results/`; session summary `tmp/unattended_v484_487.json` (2/4 PASS, wall 425.6 s, stopped_reason `completed`).
