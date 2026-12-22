# RESULT: Cava Agent self-maintenance gate v286 - 0/1 FAIL

Status 2026-12-22: v286 **failed 0/1** in the bounded unattended session on the
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model edit
applied but dropped the regex `match = re.fullmatch(...)` assignment, so the
new `try` block referenced an undefined `match` and all 8 hidden tests failed;
repair repeated the same block and produced no change. The real reference fix
is applied to the product. No capability claim follows.

- Base commit: `00dfc179` (package commit `99aa1e4c`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 2 passed,
  reference hidden 8 passed, selector resolved `(62, 64)` 3 lines, targeted
  chat_human tests 11 passed).
- Selector: `--replace-region
  src/atomzero/chat_human.py:_parse_due:lines:62:64`. Contract: `_parse_due`
  must treat an "in N days" / "N days" value whose integer conversion or date
  arithmetic overflows (e.g. 9999999999 or a 5000-digit N) as an unparseable
  due date and return `""` instead of leaking OverflowError/ValueError; valid
  today/tomorrow/ISO/in-N-days parsing stays unchanged, `reschedule_task`
  raises its documented `ValueError("due date must be ...")`, and chat
  add/reschedule turns report the due-date parse error without crashing.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v286/hidden/test_t1.py` (6 defect tests + 2 controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://plc-longitude-chemistry-wonder.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 146.2 s; wall 161.8 s; model calls 3, edit steps 2,
  `diff_lines: 19`, errors `["ValueError: edit produced no change"]`.
- Trace: baseline `6 failed, 2 passed`; plan; model output prefixed prose
  ("The block must be self-contained...") then a fenced try block using
  `days = int(match.group(1))` without the `match = re.fullmatch(...)` line;
  selector replacement removed the `match`/`if match:` lines, edit applied and
  hidden became `8 failed` (NameError on `match`, including controls); repair
  returned the same block and failed `ValueError: edit produced no change`;
  final hidden remained `8 failed`.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix (wrap `timedelta(days=int(match.group(1)))` return
  in `try/except (OverflowError, ValueError): return ""`, preserving the
  `re.fullmatch` line) applied to `src/atomzero/chat_human.py`; hidden tests
  placed in NEW separate file `tests/test_chat_human_parse_due_overflow.py`;
  combined targeted chat_human run (existing targeted + v286/v287 hidden files)
  **28 passed**.
- Real-issue tally after v286: **125/264** (v285 125/263, v286 0/1 fail).

Artifacts: `data/cava_selfmaint_v286/results/`.
