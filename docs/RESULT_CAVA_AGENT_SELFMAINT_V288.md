# RESULT: Cava Agent self-maintenance gate v288 - 1/1 PASS

Status 2026-12-22: v288 **passed 1/1** in the bounded unattended session on the
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The single model
edit lowered the Content-Type check before testing for "html", and all 8
hidden tests passed on the first attempt with no repair round. The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `00dfc179` (package commit `99aa1e4c`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 3 passed,
  reference hidden 8 passed, selector resolved `(98, 99)` 2 lines, targeted
  `tests/test_web_research.py` 13 passed).
- Selector: `--replace-region
  src/atomzero/web_research.py:index_url:lines:98:99`. Contract:
  `web_research.index_url` must decide whether to run `html_to_text` using a
  case-insensitive Content-Type check, so uppercase/mixed-case TEXT/HTML or
  APPLICATION/XHTML+XML responses are parsed into title/text/preview and short
  HTML is rejected as "no usable text", while plain text, explicit title
  override, lowercase HTML and returned chunk counts remain unchanged.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v288/hidden/test_t1.py` (5 defect tests + 3 controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://plc-longitude-chemistry-wonder.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 90.4 s; wall 107.5 s; model calls 2, edit steps 1,
  `diff_lines: 13`, errors `[]`.
- Trace: baseline `5 failed, 3 passed`; plan; model edit returned fenced block
  changing `if "html" in ctype:` to `if "html" in ctype.lower():`; edit passed
  and hidden was `8 passed`; no repair needed.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix (lowercase and guard `ctype` via
  `if "html" in str(ctype or "").lower():`) applied to
  `src/atomzero/web_research.py`; hidden tests placed in NEW separate file
  `tests/test_web_research_content_type_case.py`; targeted
  `tests/test_web_research.py tests/test_web_research_content_type_case.py`
  **21 passed** (13 prior + 8 hidden).
- Real-issue tally after v288: **126/266** (v287 125/265, v288 1/1 pass).

Artifacts: `data/cava_selfmaint_v288/results/`.
