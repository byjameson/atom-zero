# PASS: v55 7B + two-stage localizer + constrained formatter (2/3)

Status: **2/3 on the fresh v55 repo holdout**, inside the pre-registered
`1-2/3` band (`docs/PREREG_TERMINAL_TOOL_V55_7B_FORMATTER.md`). This is the
first repo-level success of the project: two real repositories were repaired
end-to-end.

## Result

| repo | attempts | target function | hidden | note |
|---|---:|---|---|---|
| `bankkit` | 1 | `transfer_fee` | **pass** | tier logic fixed first try |
| `textpipe` | 1 | `normalize` | **pass** | lowercase-every-word fix first try |
| `mazelib` | 4 | `dead_end_count` (wrong) | fail | localized to the caller, not `open_neighbors`; model returned it unchanged, formatter rejected it |

- Model: `Qwen/Qwen2.5-Coder-7B-Instruct`, 4-bit nf4, greedy, 448 tokens,
  served from a free Colab T4 via a Cloudflare quick tunnel (health:
  `{"ok": true, "model": "Qwen/Qwen2.5-Coder-7B-Instruct"}`).
- Harness: deterministic planner, two-stage localizer (test name/body →
  traceback), constrained python-function formatter, AST validation,
  unchanged-body rejection, isolated pristine `.verify_tests`.
- Transcript SHA-256:
  `cb12604305895e5f9b8890c2ec4e3d69485eb10b18aad538a68c05a30ee1eaae`
- Local copy: `data/terminal_tool_v55/rollout/`

## Misconfigured pre-run (not scored)

The first launch omitted `--tasks-root` and ran on the already-seen v51 repos:
**3/3**. It is not the gate; output is kept in
`data/terminal_tool_v55/smoke_v51_7b/`. The v55 repos were untouched until the
scored run above.

## What worked

- The 7B code model rewrites a full function correctly when the action channel
  is constrained to a python block (no `sed`, no test edits).
- Test-name localization fixed the v54 `sentence_lengths` failure
  (`test_sentence_lengths` → `sentence_lengths`).
- First-attempt success on bankkit/textpipe shows the formatter + planner are
  not the bottleneck for single-function bugs.

## Remaining failure

`mazelib`: both failing tests call `dead_end_count`, which itself calls the
buggy `open_neighbors`. The localizer stops at the directly called function.
The model returned the corpus function unchanged; the formatter rejected it
four times (working as intended).

## Scope and next step

Three small synthetic repos, one scored run. Not Terminal-Bench and not a
general capability claim. Next: add call-graph/assertion-based descent to the
localizer, then a new repo holdout under a fresh pre-registration. TB 4.1.0
remains **0/3** and held out.
