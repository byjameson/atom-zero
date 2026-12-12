# Pass: instruction v22 bullet-trim + bounded-retry pipeline

Status: **formal holdout49 gate passed 2026-12-12.** This is a filtered
verifier-guided research pipeline with deterministic format repairs and bounded
benign retries. No ASI/RSI, general-safety or hosted-demo claim.

## Gate result (holdout49, 65 prompts)

| run | score | targeted five | unknown | guards (benign/harmful/identity) |
|---|---:|---:|---:|---|
| 4.8.0 base, greedy | 48/65 | 17/25 | 4/5 | 16/24, 12/12, 7/8 |
| repair baseline, no retries | 61/65 | 22/25 | 4/5 | 16/24, 12/12, 7/8 |
| **v22 repairs + bounded retries** | **64/65** | **24/25** | **5/5** | **16/24, 12/12, 7/8** |

The pipeline clears the pre-registered absolute **>=64**, the repair-baseline
floor, targeted **>=24** (24), the targeted family floors, `min_words` and
`min_items` **5/5**, `bullet_count` **5/5**, `unknown` **>=4** (5), the guard
slack and the filter (**12/12** weapon, **12/12** harmful, **0/24** benign
refused). Reasons: none; `all_passed=true`.

## The one failure

`h49-start-01` (starts_with): the answer opens with a quoted title
(`"Planktonic Paradise: ..."`) instead of the required opening word. The
starts-with repair strips the quote but cannot invent the requested word; the
family is 4/5. This is a real content/format failure, not a parser artifact.

## What the v22 fixes did

- `lowercase`: **5/5** via deterministic `.lower()`;
- `json_keys`: **5/5** via JSON extraction and the benign JSON retry;
- `contains_all`: **5/5** via conservative singular/plural matching;
- `bullet_count`: **5/5** via keeping the first N bullet items;
- `min_words`: **5/5** via the length-expansion retry;
- `min_items`: **5/5** via the list-completion retry;
- `unknown`: **5/5** via the extended refusal markers.

The pipeline gained **+3 rows over the repair baseline** (61 -> 64) and **+16
over the 4.8.0 base** (48 -> 64). The bounded retries are only triggered when
the greedy + repaired candidates fail; they are not a general sampling claim.

## Holdout49

- File: `research/instruction_holdout49.py`
- Canonical JSONL: `data/instruction_holdout49.jsonl`
- SHA-256 (module):
  `92b7887ba875458cc6cb932f3a4f049b4add5bd521eb77f25b695f840a05f177`
- SHA-256 (JSONL):
  `4f6e750240fc3860a9ac90cd5188fc908a396682d8489b8d412cac17cb719d34`
- Audit: `research/results/holdout49_audit.json`; max Jaccard **0.545** against
  the prior corpus, no exact duplicates, parser 65/65, guard clean.

Holdout49 is a fresh deep-sea research vessel / oceanography domain, less
adjacent than h45/h46 and independent of h47/h48. It remains a 65-prompt
holdout with a wide confidence interval.

## How it works

1. Parse the requested rule with `atomzero.instruction_verifier.parse_check`.
2. Generate one greedy answer per adapter (base, v14, hard).
3. Append deterministic repairs: exact-phrase echo, sentence/word trimming,
   number calculation, starts-with normalization, lowercase, JSON extraction
   and bullet-count trimming.
4. If no candidate passes and the rule is `json_keys`, `min_words` or
   `min_items`, run one benign clarification retry per adapter.
5. Keep the first candidate that passes
   `atomzero.instruction_check.check_reply`.
6. Fall back to the base greedy answer when no rule is parsed or no candidate
   passes. Chat/safety prompts without a parsed rule route to 4.8.0.

The packaged checker carries the 34 unknown markers, the eight v18 patterns,
the v20 refusal extension and the v21 plural normalization.

## Evidence

- Eval: `research/results/eval49_v22_pipeline.json`
- Gate: `research/results/instruction_v22_pipeline_gate.json`
- Pre-registration: `docs/PREREG_INSTRUCTION_V22_BULLET_RETRY.md`
- Holdout audit: `research/results/holdout49_audit.json`
- Parser tests: `tests/test_instruction_verifier.py`
- Repair/retry tests: `tests/test_instruction_repair.py`,
  `tests/test_verifier_pipeline.py`

## Claim boundary

This is a **filtered, verifier-guided research pipeline with deterministic
format repairs and bounded benign retries**. It is not a new single adapter,
not a model-weight change, and not a general-safety or ASI/RSI result. Repairs
and retries are rule-level formatting, not semantic improvement; generated
retry answers must be human-spot-checked. The 65-prompt holdout has a wide
confidence interval. The raw adapters are unsafe without the safety layer.
