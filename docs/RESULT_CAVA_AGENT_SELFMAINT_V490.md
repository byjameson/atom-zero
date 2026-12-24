# RESULT: Cava Agent self-maintenance gate v490 - 1/1 PASS

Status 2026-12-24: v490 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates48`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model wrapped the existing title/body accumulation in `if not self._skip:`, dropping skipped-element text before title accumulation, and all 12 hidden tests passed on the first edit. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `a80bbf1f` (package commit `0f1e6951`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/web_research.py:_Text.handle_data:lines:43:48`.
  Contract: data inside skipped elements (`script`/`style`/`noscript`/`svg`,
  case-insensitive, including nested or inside `<title>`) is dropped before
  title/body accumulation; normal titles, body text, skipped body elements,
  `svg`-wrapped titles, inline markup inside titles and empty input unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v490/hidden/test_t1.py` (base 5 passed/7 failed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates48` / `cosmic-wolf-08` (node lunar-wolf-1d,
  94.70.140.195:20100, RTX 4090), SSH port-forward
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 59.7 s (gate 81.3 s); model calls 2, edit steps 1, errors
  `[]`, diff_lines 24.
- Model diff: `if not self._skip:` wrapping `if self._in_title: self.title +=
  data else: ...` — equivalent to the early-return reference fix; edit passed
  hidden 12/12 in 0.69 s on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: clean reference fix applied to `src/atomzero/web_research.py`;
  hidden tests placed in new separate file
  `tests/test_web_research_html_handle_data_skip_title_leak.py`.
- Targeted tests (main, fix sonrası): web_research pattern group **78 passed**;
  combined audit82 targeted group **576 passed in 33.78s**.
- Real-issue tally after v490: **224/465**.

Artifacts: `data/cava_selfmaint_v490/results/`; session summary `tmp/unattended_v488_491.json` (1/4 PASS, wall 397.4 s, stopped_reason `completed`).
