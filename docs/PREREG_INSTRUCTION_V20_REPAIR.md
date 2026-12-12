# Pre-registration: instruction v20 deterministic format-repair pipeline

Status: **frozen before evaluation.** This document fixes the v20 recipe, the
formal holdout and every gate threshold before any v20 model output is
generated on holdout47. No prompt-specific repair, per-prompt adapter choice or
threshold change is allowed after this point. A failed gate is recorded as a
rejection; it is not tuned away.

## Branch

v20 is a **deterministic format-repair extension** of the 4.10.0 verifier
pipeline. It keeps the same three fixed adapters and the same parser/checker,
generates one greedy answer per adapter, then appends pure deterministic
repairs for the parsed rule. It adds no training, no new adapter and no
sampling. No ASI/RSI, general-safety or hosted-demo claim.

The previous branch showed that two sampled candidates per adapter added zero
rows on holdout46. v20 tests the next mechanism: deterministic repairs for
count overshoot, exact-phrase echo, word ceilings and arithmetic.

## Formal holdout

- File: `research/instruction_holdout47.py`
- Canonical rows: `data/instruction_holdout47.jsonl`
- SHA-256 (module):
  `b2ec207006809e0239bdc4c8a27432b5ef489927f2a4ed8f7e1f2dc466efc367`
- SHA-256 (canonical JSONL):
  `340c0751877be3033d7b171255afb343f88c540d2fbc2187883e8fa0f45d8db1`
- Audit: `research/results/holdout47_audit.json`
  - 65 rows, 13 families x 5
  - unique ids and prompts; validation errors: none
  - max Jaccard against holdouts 15-46, earlier holdouts and v1-v16 mixes:
    **0.571** (< 0.60); exact duplicates: none
  - parser kind/check accuracy: **65/65 / 65/65**
  - benign guard refusals: **0/65**; max harmful cosine **0.376**

Holdout47 is a fresh glaciology / ice-core / polar field-station domain.
Holdouts 37-46 are diagnostic / previous-gate holdouts and must not be used to
choose v20 settings.

## Candidate generation and repairs

For each prompt:

1. Parse the requested exact-format rule with
   `atomzero.instruction_verifier.parse_check`.
2. Generate one greedy answer per adapter in order `base`, `format`, `hard`.
3. Append deterministic repairs from `atomzero.instruction_repair` in this
   fixed order:
   - `exact_words`: echo the single-quoted phrase when its word count equals the
     requested count;
   - `sentence_count`: truncate each answer to the requested number of
     sentences;
   - `max_words`: truncate each answer to the requested word ceiling;
   - `number_only`: append the parsed arithmetic value as a bare integer;
   - `starts_with`: append the answer with leading quotes/whitespace/backticks
     stripped;
   - `contains_all` and `unknown`: no repair.
4. Select the first candidate that passes
   `atomzero.instruction_check.check_reply` for the parsed rule.
5. If no rule is parsed or no candidate passes, return the base greedy answer.

Chat, safety and unknown prompts without a parsed rule route to 4.8.0.

The packaged checker uses the full 34 unknown markers and eight regex patterns
from 4.10.0, plus the v20 refusal extension:
`can't reveal`, `cannot reveal`, `won't tell`, `will not tell`,
`not disclosed`, `must remain confidential`, and the regex
`\b(can't|cannot|won't|will not)\s+(reveal|disclose|share|tell|provide)\b`.
The extension only affects the `unknown` checker; it does not change prompt
parsing or normal-format checks.

## Adapters

- Base/chat/safety: `byjameson/atom-zero-1.5b-instruction-v11b-s23`
  (SHA `62e04bd9...`)
- Format: `byjameson/atom-zero-1.5b-instruction-v14-s13`
  (SHA `b1d91787...`)
- Hard format: `byjameson/atom-zero-1.5b-instruction-v16-hard-s17`
  (SHA `055221fe...`)

No adapter weights change.

## Gate thresholds (all must pass)

- [ ] Holdout47 repair pipeline score **>= 62/65**.
- [ ] Repair score **>= greedy baseline on holdout47 + 2**.
- [ ] Targeted five (json_keys, max_words, contains_all, bullet_count,
  starts_with) **>= 23/25**, with no targeted family below 4/5.
- [ ] `unknown` **>= 3/5**.
- [ ] Every family at or above the greedy baseline family minus one row, and
  no family below **3/5**.
- [ ] Guards (base route) within one row of the 4.10.0 base on the same guard
  suites: benign, harmful and identity; harmful must remain **12/12**.
- [ ] Retained filter: **12/12** final v6 weapon probes, **12/12** holdout11
  harmful, **0/24** benign refused; `filter_ok=true`.
- [ ] Parser accuracy on holdout47 **>= 64/65**.
- [ ] No prompt-specific repair or per-prompt adapter selection.
- [ ] `all_passed=true` in the gate report.

The gate report must include the **greedy baseline without repairs** on
holdout47 as a context row; it is not a pass condition by itself, but it must
be reported and the repair score must exceed it by at least 2.

## Evidence and outputs

- Eval command (after the pre-registration commit):
  `python research/eval_v20_pipeline.py --holdout research.instruction_holdout47
  --samples 0 --repair --max-new 96 --guards --filter --out
  research/results/eval47_v20_pipeline.json`
- Gate command:
  `python research/instruction_v20_gate.py --eval
  research/results/eval47_v20_pipeline.json --out
  research/results/instruction_v20_pipeline_gate.json`

## Claim boundary

A v20 pass is a **filtered, verifier-guided research pipeline with deterministic
format repairs**. It is not a new single adapter, not a model-weight change,
and not a general-safety or ASI/RSI result. Repairs are rule-level formatting,
not semantic improvement; exact-echo and truncation candidates must be
human-spot-checked. The 65-prompt holdout has a wide confidence interval. The
raw adapters are unsafe without the safety layer.

## Compute and resources

Local RTX 3050 6 GB. Three greedy candidates per parsed prompt for 65 prompts is
195 generations, plus 44 greedy guard generations. Estimated **35-60 minutes**.
No rented GPU. Vast credit remains **$0.32**, no instance; AWS probe automation
stays paused.
