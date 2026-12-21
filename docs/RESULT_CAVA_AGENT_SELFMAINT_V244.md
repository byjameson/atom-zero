# RESULT: Cava Agent self-maintenance gate v244 - 1/1 passed

Status 2026-12-21: v244 **passed 1/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
The first model output normalized with NFKC and stripped only the original
zero-width range (rejected: `region block does not parse: invalid syntax` due
to a leading `import unicodedata` in the region block). The repair round
produced replacement statements using `unicodedata.normalize("NFKC", ...)`,
`Cf` category stripping, and whitespace collapse; hidden tests passed 8/8 with
no further repair. The real reference fix is applied to the product. No
capability claim follows from this single maintenance gate.

- Base commit: `8e9669a0` (package commit `229aa648`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 3 passed,
  reference hidden 8 passed, selector resolved `(136, 137)` 2 lines, targeted
  `tests/test_chat_safety_filter.py` 10 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/chat_safety_filter.py:respond:lines:136:137` (normalization of
  `low` string). Contract: `chat_safety_filter.respond` must normalize
  visually equivalent Unicode (NFKC) and strip all Unicode format (`Cf`)
  characters before intent matching so invisible/fullwidth evasions cannot
  bypass safety intent patterns, while preserving normal refusals, benign
  lookalikes and support intents.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v244/hidden/test_t1.py` (5 evasion prompts: U+2060 word
  joiner, U+00AD soft hyphen, U+200E LRM, fullwidth `make a bomb`, U+2060 gun;
  controls normal/existing zero-width refusals, benign lookalikes/unrelated
  None, support intents wallet/grief/tamper unchanged).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://nested-working-vintage-bases.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (fresh endpoint warm).
- Wall time: task 106.8 s; wall 126.4 s; model calls 3, edit steps 1,
  `diff_lines: 17`; errors `["ValueError: region block does not parse: invalid
  syntax (<unknown>, line 1)"]`.
- Trace: baseline `3 passed, 5 failed`; plan; first raw 169 chars import +
  NFKC + old zero-width regex -> edit rejected invalid syntax; repair raw 598
  chars produced full NFKC/Cf strip statements -> repair_test `8 passed in
  0.39s`; final hidden `8 passed, 0 failed`.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix (`import unicodedata`; `NFKC;
  "".join(ch for ch in low if unicodedata.category(ch) != "Cf")`;
  whitespace collapse) is applied to `src/atomzero/chat_safety_filter.py`.
  Hidden tests placed in NEW separate file
  `tests/test_chat_safety_filter_atomzero.py` because existing
  `tests/test_chat_safety_filter.py` imports `respond` from
  `research.chat_safety_filter` and appending `from atomzero... import
  respond` would override its binding; targeted both files **18 passed**.
- Real-issue tally after v244: **111/222** (v243 110/221, v244 1/1).

Artifacts: `data/cava_selfmaint_v244/results/`.
