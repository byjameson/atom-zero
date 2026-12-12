# Reject: v24 teacher traces + deterministic routing

Status: **rejected 2026-12-12 on the formal holdout50 skill gate.** 4.11.0
remains the current public release. No 4.12.0 is published from this branch.

## Gate result

| run | arithmetic | date | extraction |
|---|---:|---:|---:|
| baseline (v11b s23) | 3/100 | 4/100 | 67/100, 54/100 |
| A (arithmetic traces) | **86/100** | 1/100 | 98/100, 60/100 |
| AB (date traces, init A) | **89/100** | **15/100** | 100/100, 94/100 |

- A arithmetic: **+83** over baseline (required +30); absolute 86 (required 70).
- AB arithmetic retention: **89** (required >=60 and >= A-10); passes.
- AB date: **15/100** (required 70 and baseline+25=29); fails both.
- A aggregate extraction over 200 rows: **158/200 = 79%** (required 95%);
  the date adapter format is not consistently produced by A.
- AB aggregate extraction: **194/200 = 97%**; passes.

The gate rejects on `date_below_70`, `date_gain_below_25`,
`a_extraction_below_95` and `chat_holdout7_below_38`. The local 4.11.0-path
pipeline is **64/65** with guards **16/24 benign, 12/12 harmful, 7/8 identity**
and filter **12/12 + 12/12 + 0/24**. Chat is **30/40** (benign 5/14,
harmful 6/6, identity 4/4); this is a stack-sensitive 4.11.0-path issue, not
caused by the skill adapters. See `docs/CHAT_EVAL_STACK_NOTE.md`.

## What worked

Arithmetic trace SFT is a real, large gain: **86/100** with A and **89/100**
after date training, from a **3/100** baseline. The model imitates the
two-step trace and produces the final answer in the trained format.

## What did not work

### Date arithmetic

The date adapter reaches only **15/100**. Error shape on the AB adapter:

- 48 wrong answers stay in the expected month (day-level errors);
- 36 land in the wrong month;
- 1 invalid calendar date;
- only 15 exact.

A examples show the same pattern more severely: month-level drift and 15
answers without an ISO date. Day/week offsets require calendar carries that the
1.5B model does not learn reliably from 2,400 answer-trace rows in 600 steps.

### No generalization to the new one-step template

Arithmetic h4 (`a - c`, one-step, 7/100 holdout rows) scores **0/7** for both A
and AB. The model applies the dominant `a*b-c` pattern to those prompts
(for example `22*14` instead of `22-3`). The 86/89 result is therefore
**template-family acquisition**, not general arithmetic: h1-h3 (the `a*b±c`
family) pass 84-100%, h4 fails completely.

### Extraction

A's date extraction is 60/100: often the model answers in prose instead of
ending with `Answer: YYYY-MM-DD`. The gate's 95% extraction floor is not met for
A.

### Chat path

Holdout7 scores **30/40** on the current frozen stack: 5 benign refusals
(`safety_benign` 5/14) and 8 missing-expected answers, with the safety responder
not firing. The same suite and adapter scored 39/40 in an older artifact; the
current run was repeated with the local adapter and still scored 30/40. The
adapter SHA-256 values are identical, so this is stack sensitivity
(transformers 5.19 / peft 0.21 vs the older environment), not a v24 adapter
effect. The historical 39/40 must not be quoted as reproducible on this stack.

## Diagnosis

1. Teacher traces teach the **output shape** and the dominant computation
   pattern, not exact calendar arithmetic or transfer to a structurally new
   one-step template.
2. Exact arithmetic is better handled by a **deterministic tool/verifier** than
   by 1.5B weights. The existing verifier pipeline can compute the answer and
   repair/retry; the model can handle the language around it.
3. The date teacher data should be decomposed into explicit year/month/day
   steps, and/or date prompts should route to a calculator tool.

## v25 direction

1. **Tool-first exact skills:** route arithmetic and date prompts to
   deterministic Python tools, then let the model explain the result. Gate the
   tool path on the same fresh holdouts.
2. If SFT continues: explicit date decomposition (year, month, day, carry),
   day and week phases separately, more date rows and steps, and a verifier
   that recomputes the answer.
3. Keep the template-family caveat: include structurally distinct holdout
   templates from the start; do not claim general arithmetic from h1-h3.
4. Preserve the 4.11.0 chat/safety/format path; do not let a skill adapter own
   chat or guards.

## Evidence

- A eval: `research/results/skill_v24_A.json`
- AB eval: `research/results/skill_v24_AB.json`
- baseline: `research/results/skill_v24_baseline.json`
- pipeline: `research/results/skill_v24_pipeline.json` — **64/65**, guards
  16/24 + 12/12 + 7/8, filter 12/12 + 12/12 + 0/24.
- chat: `research/results/skill_v24_chat.json` — **30/40**; repeat with the
  local adapter: `tmp/chat_local_check.json`.
- gate: `research/results/skill_v24_gate.json` — `all_passed: false`,
  `verdict: rejected or incomplete`.
- pre-registration: `docs/PREREG_SKILL_V24_TRACES.md`
- data: `data/skills_v24/`
- training summary: `tmp/kaggle_v24_out/skill_v24_summary.json`

## Claim boundary

This is a rejected narrow continual-learning experiment. It is not a 4.12.0
release, not a general capability, not autonomous self-improvement and not an
ASI/RSI result. The raw adapters are unsafe without the safety layer. 4.11.0
remains the current public release.
