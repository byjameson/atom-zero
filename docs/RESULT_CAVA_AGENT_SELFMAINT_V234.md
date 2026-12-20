# RESULT: Cava Agent self-maintenance gate v234 - 0/1

Status 2026-12-21: v234 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
The first model edit added `try: limit = int(limit) except (ValueError,
TypeError): return []` followed by `if limit <= 0: return []`. This rejected
non-positive numbers and `False`, but coerced `True` to `1` (still performing
HTTP calls), so hidden improved from baseline 3 passed / 6 failed to 5 passed
/ 4 failed (`diff_lines: 18`). The repair round returned the identical body
and was rejected with `ValueError: edit produced no change`; final hidden
stayed 5 passed / 4 failed. The real reference fix is applied to the product.
No capability claim follows.

- Base commit: `0143c3c6` (package commit `b52d5842`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 3 passed,
  reference hidden 9 passed, selector resolved `(114, 114)` 1 line, targeted
  `tests/test_web_research.py` 4 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/web_research.py:wikipedia_research:lines:114:114` (`api =
  f"https://{lang}.wikipedia.org/w/api.php"` line before API calls). Contract:
  `wikipedia_research` must return `[]` without HTTP requests for non-positive
  or non-integer/bool `limit` while preserving valid positive limits, title
  ranking, cap of 5, and extraction behavior.
- Hidden tests: 9 collected tests in
  `data/cava_selfmaint_v234/hidden/test_t1.py` (6 parametrized limits
  `[0, -1, -5, -20, True, False]` asserting [] with zero HTTP calls and no
  memory writes; controls for valid limit 1 exact-title preference, valid
  limit 2 and cap 5, empty search results).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://dressed-professional-tuning-summit.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 92.6 s; model calls 3, edit steps 2, `diff_lines: 18`;
  errors `["ValueError: edit produced no change"]`.
- Trace: baseline `3 passed, 6 failed`; plan; first model raw 126 chars used
  `int(limit)` coercion + <=0 return; edit applied -> hidden `5 passed, 4
  failed`; repair identical body rejected no-change; final hidden `5 passed,
  4 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`if isinstance(limit, bool) or not
  isinstance(limit, int) or limit <= 0: return []`) is applied to
  `src/atomzero/web_research.py`; the 9 hidden tests are appended to
  `tests/test_web_research.py` (**13 passed**).
- Real-issue tally after v234: **109/212** (v233 109/211, v234 0/1).

Artifacts: `data/cava_selfmaint_v234/results/`.
