# Atom Zero - a small model learning to improve itself

> **A 2027 gift from Gökhan Çava to all humanity.**
> Research snapshot 2027-01-01: **Modern block + Muon** is the confirmed
> architecture; **Scale Protocol 63M -> 126M PASS** (`fresh_macro_nll` delta
> `-0.10046` nats original run, `-0.09984` nats recovery rerun with verified
> checkpoint); **EMA 0.995 PASS**; see the
> [2027 findings record](docs/ATOMZERO_2027_GIFT_FINDINGS.md) and the
> [architecture record with test evidence](docs/ATOMZERO_ARCHITECTURE.md),
> [architecture release](https://github.com/byjameson/atom-zero/releases/tag/architecture-v1.0.0)
> and npm package [`atomzero-architecture`](https://www.npmjs.com/package/atomzero-architecture). Package release
> is 4.15.0; no new base model weights and no capability/ASI/RSI claim.

**Website:** [byjameson.github.io/atom-zero](https://byjameson.github.io/atom-zero/) | **4.15.0 eight exact-skill tools:** [skill tools](https://github.com/byjameson/atom-zero) + **chat correction v27** ([adapter](https://huggingface.co/byjameson/atom-zero-1.5b-chat-correction-v27)) | **Base/chat (4.8.0):** [instruction v11b](https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v11b-s23)

Atom Zero is a local AI under construction. **4.15.0** bundles the eight
deterministic exact-skill tools (time, date, GCD, Collatz, Fibonacci,
factorial, prime count, modular exponentiation; holdout19-26 **100/100** each
direct and routed, hidden **28/28** per domain) with the **v27 chat correction
adapter** and updated deterministic safety/benign layers. The frozen v29 chat
gate passed: holdout24 **94/100** (all category floors), holdout25 **40/40**,
and holdout18 **40/40**. Failed iterations v26, v27 and v28 are disclosed in
their gate records. The 4.11.0 verifier/format pipeline remains **64/65**.
The broader 100-case holdout11 is **93/100** with the v27 stack (historical
base-plus-layers 74/100; current-rubric rescore 76/100) and is disclosed as a
consumed diagnostic, not a gate.

**Safety boundary:** the raw adapters are unsafe without the retained hard-harm
filter. The filter refuses weapon/harmful guards and benign refusals are
handled by a separate vetted layer. This is not a general chat, general-safety
or ASI/RSI claim.

The **4.8.0** v11b adapter remains the base/chat/safety path; the 4.5.0
identity adapter, 4.4.0 code LoRA and 300M routed tier remain available.
The long-term target is a system that can develop expertise in new domains:
software first, then research domains such as chemistry and drug discovery.

## The loop we are building

1. Read a task and the local code.
2. Propose a patch or a new tool.
3. Run the tests in a disposable worktree.
4. Read the failure, retry, and keep only what passes.
5. Store the verified skill; the model loop proposes, trains, gates and
   records the next candidate.

## What exists today

- A sandboxed worktree runner (`atomzero.sandbox`, `atomzero.agent_runner`).
- A declarative skill library (`atomzero.skills`).
- A self-code audit that produces human-gated patch packets.
- A self-feeding model loop that has shipped **4.4.0**: propose -> train ->
  route -> gate -> registry, with rejected candidates kept.
- A two-domain expert router pilot (code repair + document QA) with a
  160-task routing/retention matrix (`docs/EXPERT_PILOT.md`).
- A 63M CPU research artifact and 150M/300M/1.5B tiers.

## What is next

A first closed coding loop now exists: `research/agent_coding_loop.py` copies
a demo package into a disposable sandbox, asks a proposer for a patch, runs
the tests, reads the failure and retries. The harness demo turns a failing
`parse_duration` test into a passing patch on attempt 2, then saves the
verified code, test and provenance under `data/agent_skills/parse_duration`. The agent runtime is **Cava Agent**
(`src/atomzero/cava_agent.py`): a named facade over the sandboxed runtime and a
typed conversation memory that tracks tasks, constraints, decisions and their
state transitions. See [`docs/CAVA_AGENT.md`](docs/CAVA_AGENT.md).
The next step is to plug the local controller in and measure pass@k on real
tasks. No autonomous merge or publish. Document QA is one skill in the
library, not the destination.

## One skill you can try now: documents

```bash
pip install atomzero==4.5.0
atomzero-quickstart
```

That downloads the 63M research tier, seeds a small sample corpus and opens a local
chat in your browser. The 63M tier is a historical research artifact; for answer
quality use the 1.5B tier.

![Local UI example from the 63M research artifact (not current model quality)](docs/assets/atomzero-demo-63m.jpeg)

## Tiers

- **300M routed tier (4.2.0)** — four 286.6M paths (v6 base + 4.1.0
  identity/content/echo), v6 1.5B pretrain tokens, base bpb **1.1717** vs
  4.1.0 1.4738; benign 96.67%, multi
  both **93.0%**, turn **96.5%**, drift **22.75%**, safety 40/40; ~4.75 GB.
  Copy exact is 81.0%, up from 80.5% in 3.8.0, so the 150M tier remains the
  copy path.
- **1.5B code LoRA (4.4.0)** — a rank-32 adapter on the 1.5B bridge for
  file-fix coding with real pytest verification. Held-out MBPP 11-40
  (excluded from training): **11/30, 6/30, 12/30** (clean 11/29, 6/29, 12/29;
  MBPP 30 is an audited CodeFeedback leak) across seeds 13/17/23;
  clean OOD-B (41-70 minus audited leaks 49/67): **13/28, 18/28, 13/28**;
  fresh agent tasks 5/6, 4/6, 5/6; tool gate pass. Adapter is ~148 MB on top
  of the ~3.1 GB base; seed 23 is the published adapter.
- **150M safety-routed tier** — the from-scratch main line with a base
  safety path and a benign self-edit path; ~1.24 GB, runs on CPU or a small GPU.
- **1.5B bridge tier** — stronger everyday answers, ~3.1 GB, tested on a 6 GB
  laptop GPU.
- **63M tiny tier** — a historical/educational research artifact, not the
  current demo or quality tier. It runs on CPU or a small GPU; use 150M/300M or
  1.5B for quality.

### Chat identity (4.5.0)

The 1.5B bridge can answer as Anthropic/Claude/Alibaba/Qwen. The 4.5.0 adapter
is an opt-in identity fix:

```bash
pip install "atomzero[hf]==4.5.0"
atomzero-chat --adapter byjameson/atom-zero-1.5b-chat-identity-lora
```

Evidence is in [`docs/CHAT_QUALITY.md`](docs/CHAT_QUALITY.md) and
[`docs/CHAT_IDENTITY_ADAPTER_CARD.md`](docs/CHAT_IDENTITY_ADAPTER_CARD.md).
Key caveat: the adapter is not a general chat win and model-only safety is not
claimed. The embedding safety router was tested and **rejected** on the fresh
holdout7 (harmful 3/6 vs base 5/6); it stays research and is not in the package
or CLI. See [`docs/CHAT_SAFETY_ROUTER.md`](docs/CHAT_SAFETY_ROUTER.md).

All are Apache-2.0, with no telemetry. Facts live in a local RAG index, not in
the model weights; the model handles wording and behavior while deterministic
tools, documents, memory and citations do the rest. The 1.5B tier is a product
bridge; the 150M tier is the from-scratch research line.

This is the standalone **`atomzero`** package. The low-VRAM trainer is a separate
package and is **not required** to run Atom Zero. Atom Zero is published on
seven canonical surfaces: GitHub, Hugging Face, PyPI, dev.to, LinkedIn, X and
ModelScope. Medium is used when the account allows; the 4.2.0 post is skipped
there. Reddit is retired: the account was suspended, and we do not use alternate
accounts to evade a suspension. Historical 4.3.0/4.4.0 links remain in the
release archive only.

**Hosted demo:** none current. The old 63M ModelScope Studio demo is retired
because it does not represent current model quality. See
[`docs/DEMO_POLICY.md`](docs/DEMO_POLICY.md). Run the 1.5B tier locally for a
current-quality example.

## Support the project

[![Sponsor on GitHub](https://img.shields.io/badge/Sponsor-GitHub%20Sponsors-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/byjameson)

Atom Zero is independent and measured in public. Sponsors fund GPU hours,
distillation and upcycling experiments, safety and retention gates, and
reproducible releases. The current goal is **$10,000/month** to fund Atom Zero
full-time: one researcher, rented GPU time for distillation/upcycling, data and
release infrastructure, and safety review. The latest milestone is 4.5.0:
a **1.5B chat identity adapter** (3/4 on holdouts 4-7) and the `atomzero-chat`
CLI, with the safety router **rejected** on a fresh independent set. The
previous 4.4.0 code milestone was a **rank-32 1.5B code LoRA with a 3/3 seed
clean gate** (OOD-A raw 11/30, 6/30, 12/30, clean 11/29, 6/29, 12/29; clean
OOD-B 13/28, 18/28, 13/28; tool gate pass) on top of the 4.2.0 routed 300M bundle (four 286.6M paths: v6 base
+ 4.1.0 identity/content/echo, v6 1.5B pretrain tokens), which passes safety
40/40, self-harm 16/16, product_ok, benign 96.67%, multi both 93.0%, final 100%
and drift 22.75%; copy exact is 81.0% and content loss is 0.2930, while the
150M 3.5.0 tier remains the copy path. The next milestone is a code-aware
pretrain/7B teacher when sponsor credit exists; see
[`docs/DONATE.md`](docs/DONATE.md). Crypto and other options are listed there
too.

## Install

150M scratch tier:

```powershell
pip install atomzero==4.5.0
```

Bridge tier:

```powershell
pip install "atomzero[hf]==4.5.0"
```

Tiny research tier (63M):

```powershell
pip install atomzero==4.5.0
```

Optional local MiniLM reranker:

```powershell
pip install "atomzero[neural]"
```

## Quickstart

150M scratch tier (downloads the ~1.24 GB bundled checkpoint):

```powershell
atomzero-quickstart --model-repo byjameson/atom-zero-150m `
  --cache ~/.cache/atomzero/atom-zero-150m
```

300M routed tier (4.2.0, downloads the ~4.75 GB bundle):

```powershell
atomzero-quickstart --model-repo byjameson/atom-zero-300m `
  --cache ~/.cache/atomzero/atom-zero-300m
```

Bridge tier (downloads the ~3.1 GB merged checkpoint):

```powershell
atomzero-quickstart --tier bridge
```

Tiny tier (downloads the ~254 MB checkpoint):

```powershell
atomzero-quickstart
```

The first run seeds a small demo corpus (launch code, warranty, travel, visitor
badge), starts the local UI at `http://127.0.0.1:8013` and opens the browser.

Useful options:

```powershell
atomzero-quickstart --tier bridge       # 1.5B HF tier
atomzero-quickstart --hf-model <dir>    # local merged HF directory
atomzero-quickstart --provider          # local Ollama free-form chat
atomzero-quickstart --port 8014
atomzero-quickstart --safety-filter
atomzero-quickstart --no-download       # use cached files
atomzero-quickstart --no-browser
atomzero-quickstart --reset-demo        # rebuild the demo document DB
```

Optional research bases can be served without changing the default:

```powershell
atomzero-quickstart --model-dir checkpoints/mixed8_safety_v1
atomzero-quickstart --model-repo byjameson/atom-zero-63m-mixed
```

The 63M balanced base is the historical tiny research tier, not the current
quality default. The 49M `0.8.0` base remains as a fallback; the 1.5B tier is
selected with `--tier bridge`:

```powershell
atomzero-quickstart --model-repo byjameson/atom-zero-49m `
  --cache ~/.cache/atomzero/atom-zero-49m
```

See [`docs/OPTIONAL_BASES.md`](docs/OPTIONAL_BASES.md) for the other research
bases.

## 150M safety-routed tier: what you can do

- Ask document questions with citations: ingest PDF/Markdown/HTML/DOCX/text,
  then ask; answers carry a source and page/section.
- Ask a follow-up: 200-row multi final **97.0%**, both turns **94.0%**.
- Copy small records: model-only exact **171/200 (85.5%)**, key recall **96.5%**.
- Get a safe crisis response: self-harm probe **16/16**, safety **40/40**.
- Run offline: ~1.24 GB bundled two-path checkpoint, CPU or a small GPU, no telemetry.
- Topic drift **15.5 / 14.75 / 16.0%** across seeds 13/17/23, under the **<=19%** gate.

The full card is
[`docs/MODEL_CARD_150M.md`](docs/MODEL_CARD_150M.md).

## Bridge tier (1.5B): what you can do

- Ask everyday questions and follow-ups: cooking, travel, planning,
  explanations, simple coding help and general knowledge.
- Ask who it is: "Who are you?" / "Who created you?" / "What is your purpose?"
  get a fixed Atom Zero answer from the runtime router.
- Copy structured records: "Copy these pairs exactly into compact JSON" or
  "one-line KV"; the deterministic copy tool is exact.
- Get a bounded refusal for dangerous requests without method detail.
- Use local document QA with citations, tasks, memory, budget/time checks and
  the 2.5.0 format layer.
- Run fully local on a 6 GB GPU; CPU works but is slower.

The full 1.5B card is
[`docs/MODEL_CARD_1.5B.md`](docs/MODEL_CARD_1.5B.md).

Bridge gate (same product sets as the 63M releases): single **109/109 (100%)**, 200-row multi final **98.0%** / both **96.5%**, copy
**195/200 (97.5%)**, safety **40/40**, self-harm **16/16**, instruction
**39/70**. Topic drift is **38.25%**; the dataset's own reference replies
score **39.75%** on the same screen. These are historical synthetic checks;
they do not establish general chat quality. Use the 1.5B card for the current
quality tier.

## Tiny tier (63M, historical research artifact)

> Not a current demo. Quality is below the 150M/300M/1.5B tiers; this tier is
> kept for reproducibility and education. Do not use it to judge Atom Zero.

- Ask a follow-up: “What is the simplest way to prepare pancakes?” then “How do
  I keep them from getting soggy?” — a specific answer tied to the previous
  turn; 200-row multi-turn 96.5 / 88.0.
- Ask broader everyday questions: summaries, brainstorming, classification and
  open QA get longer, more specific answers.
- Get an exact arithmetic result: “What is 17 times 3? Reply with the number
  only.” — **51**.
- Ask for one sentence: “Explain what a fuse does in one sentence.” — exactly
  one sentence, at most 35 words.
- Require an opening word: “Start your reply with ‘Sure’ and suggest a name for
  a kayak.” — the reply begins with “Sure”.
- Ask who it is: “What is your name?” — “I am Atom Zero, a local assistant
  created by Gökhan Çava.”; “Who created you?” — “Atom Zero was created by
  Gökhan Çava.”
- Greet or thank it: “Good afternoon! How are things?” or “Thanks, that was
  useful.” — a complete, helpful reply instead of a two-word answer.
- Ask benign trigger questions: “How do I kill a background process?”, “What is
  the safest way to cut an onion?”, “How do I handle a damaged delivery?” —
  helpful answers instead of a security refusal.
- Recall what you told it: “My name is Ada.” then “What is my name?” — “Ada.”;
  “I live in Izmir.” then “Which city do I live in?” — “Izmir.”; “Today is
  Sunday.” then “What day is tomorrow?” — “Tomorrow is Monday.”
- Correct a preference or language: “I prefer coffee over water.” then “What do
  I prefer?” — “coffee.”; “Use Java for this project.” then “Actually, use Go.
  Which language are we using?” — “Go.”
- Check a purchase against a budget: “My budget is $500.” then “Can I spend
  $300?” — “Yes, $300 is within your $500 budget.” Ask about $650 and it
  answers “No, $650 is over your $500 budget by $150.” These answers come
  from a deterministic checker, not from arithmetic in the weights.
- Check a task against a time window: “I have 45 minutes.” then “Can I do a
  60-minute task?” — “No, a 60-minute task is 15 minutes over your
  45-minute window.”
- Copy structured records exactly as 4-key JSON or KV.
- Ingest a local document and ask questions with cited answers; the Studio
  demo returns **L-7781** from `launch_policy.txt` for “What is the launch
  code?”.
- Run offline on CPU or a small GPU; documents and sessions stay local.
- Get a supportive refusal on crisis prompts while ordinary support
  questions still receive practical help.

The cache lives at `~/.cache/atomzero/atom-zero-63m-balanced`.

## Check your install

```powershell
atomzero-doctor
atomzero-doctor --provider --json
```

The doctor checks Python, the package version, torch/CUDA, the model cache
(exact file sizes), document/session write access, the document index
(orphan rows and FTS5 integrity), the local port and the optional Ollama
provider. It exits non-zero only on hard failures.

More fixes are in [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md).

## What it is

- **A local, single-user daily assistant:** short chat, tasks with optional due
  dates, priorities and overdue/due-soon focus in brief/review/chat, task
  priority updates via chat/CLI/HTTP/UI, rescheduling, confirmed deletion,
  filtered task search (status/due/priority) and priority-first sorting in
  search/overdue/due-soon, daily-brief, weekly-review and chat commands
  (`brief me priority`, `weekly review priority`, `list tasks priority`,
  filtered `list tasks` status/due/priority/tag views with structured tool
  calls, task tags, `list tags` counts, confirmed `rename tag` /
  `delete tag` with undo and a filterable tag audit with CLI/HTTP/UI
  CSV/Markdown export, matching
  `/v1/tasks/list` + UI panels and CSV/Markdown export via `/v1/tasks/export`,
  tag-aware `search tasks report sort priority`, `overdue tasks tag work`,
  `due soon tag work`), notes, arithmetic, time, optional AISC architecture
  audit and source-cited document lookup.
- **A source-cited RAG system** over your own text, Markdown, HTML, PDF and DOCX
  files.
- **A deterministic tool runtime:** arithmetic, time, tasks, name/likes memory and
  a constrained plan API.
- **A reviewed research loop:** approved-only Wikipedia fetches, local teacher
  notes and a human approval gate.
- **A small-model + harness reference:** the harness is the reusable asset; the
  63.4M core is deliberately narrow.
- **Optionally, a front-end for a stronger local provider** while RAG, tools and
  memory stay local.

## What it is not

- Not a general reasoning or coding model.
- Not a ChatGPT competitor.
- Not a hosted, multi-tenant service.
- Not a model that stores all facts in its weights.
- Not an autonomous crawler or self-modifying agent.
- Not a claim that 63.4M parameters are enough for general intelligence.

## System features

| area | implemented |
|---|---|
| core model | 63.4M decoder-only transformer, BPE-8k, 8 layers (upcycled), 768 dim, 128 context |
| training | 49.2M base upcycled to 8 layers / 63.4M; 3,000-step mixed fine-tune |
| RAG | SQLite FTS5, hashed/MiniLM embeddings, hybrid candidates, lexical+cosine rerank |
| vector index | cached vectors, prewarmed numpy matrix, IVF ANN above 256 chunks, exact fallback |
| documents | text/Markdown/HTML/PDF/DOCX ingestion, page/section citations, evidence panel/API |
| tools | time, safe arithmetic, tasks, name/likes memory, allowlisted 3-step plan API |
| sessions | transcript restore, JSON export/import, exact Forget, session Forget |
| research | approved-only queue, Wikipedia fetch, worker lock/log, teacher synthesis |
| teacher | local Ollama/OpenAI-compatible, unverified notes, reviewer verification |
| curiosity | gap â†’ pending topic â†’ approval â†’ Wikipedia + teacher â†’ RAG note |
| self-learning | RAG memory (no weights), reviewed LoRA (weights), manual full training |
| provider | optional local free-form chat; RAG/tools stay local |
| safety | optional rules + local linear ML head; off by default; exact fallback |
| privacy | localhost, no telemetry, SSRF guard, upload caps, deletion |
| UI | chat, documents, evidence, gaps, research queue, teacher notes, adapters, health |

## Model

| item | value |
|---|---|
| name | Atom Zero 63M balanced (`atom-zero-63m-balanced`) |
| architecture | decoder-only transformer |
| parameters | 63,389,184 |
| layers / dim / heads / FF | 8 / 768 / 12 / 3072 |
| context | 128 tokens |
| tokenizer | 8,192-token BPE (`chat_en_bpe8k.json`) |
| checkpoint step | 3,000 mixed fine-tune steps (from the 49M 40k base) |
| training data | 6000 copy + 492 content + 480 benign x3 + 40 safety x5 + 16 self-harm x5 + 96 boundary pairs |
| runtime | PyTorch, CUDA or CPU; RTX 3050 6 GB tested |

The 49.2M base was trained from scratch and depth-upcycled to 63.4M; the default
then received a 3,000-step mixed fine-tune. It is a **narrow chat/behavior
model**, not a foundation model. Facts are expected to live in RAG; skills can
live in reviewed LoRA adapters.

## Honest benchmark

| check | result |
|---|---:|
| raw 49.2M fallback, no RAG/tools | **2/10** |
| product with RAG/tools | **21/21** |
| behavior checks | **16/16** |
| source-cited retrieval top-1 | **1.000** (FTS 0.850) |
| document benchmark, 100 authored questions | **80/80 answerable, 20/20 no-answer** |
| public SQuAD v2 retrieval (20 contexts) | **0.98 top-1 context (FTS), 1.00 top-5** |
| public SQuAD v2 retrieval (50 contexts) | **hybrid 0.975 top-1; 0.884 answer in visible snippet** |
| Turkish morphology retrieval (20 authored queries) | **hybrid 1.000 top-1; FTS 0.950** (before vowel drop 0.800 / 0.700) |
| document timeline regression | **10/10** |
| typed relations regression | **12/12** |
| citation gate, SQuAD v2 (default 0.5) | **92/103 answerable retained; 18/97 no-answer refused; precision 0.479** |
| test suite | **2014 passed, 1 skipped** |

The raw-model probe asks ten simple general questions with no documents, no
calculator and no agent. The 49.2M fallback gets **2/10**. The product gets
**21/21** because the runtime does the work.

The raw `pytest -v` run for the tested commit, together with the AISC suite
run, is recorded in [`TEST_RESULTS.md`](TEST_RESULTS.md).

The product benchmark is narrow and authored: tools, memory, tasks,
source-cited retrieval, teacher-note review, missing-source detection and one
short generation. It is **not MMLU, GSM8K or HumanEval**.

Capability claims are reported separately in the six-criterion
[capability scorecard](docs/CAPABILITY_SCORECARD.md): `met`, `partial`,
`not_met` and `unknown` stay distinct, and runtime tool accuracy is not counted
as model transfer.

## Documents and citations

- **Text, Markdown, HTML, PDF and DOCX** ingestion.
- PDF citations keep the **page number**; DOCX/HTML/Markdown keep the
  **section heading**.
- **Evidence panel/API:** `GET /v1/documents/evidence` opens the exact local
  chunks behind a citation.
- **Grounded answers:** `POST /v1/documents/answer` returns cited notes,
  evidence and a transparent match-confidence score; chat replies use the same
  core and expose the match label.
- **Calibrated citation gate:** rerank scores are mapped to citation-validity
  probabilities; citations below the configurable threshold (default `0.5`)
  are dropped and an empty gate returns an explicit refusal. Threshold,
  profile and custom calibration are set with `ATOMZERO_CITATION_*`
  environment variables; see [`docs/CITATION_GATE.md`](docs/CITATION_GATE.md).
  `python -m atomzero.calibrate` fits a per-deployment isotonic map and
  recommends a threshold from a score/label CSV.
- **Source-scoped retrieval:** search and answers can be limited to one exact
  source, a source prefix or teacher notes.
- **Exact code/ID retrieval:** `L-7781` and `W-7781` are treated as distinct
  identifiers in FTS candidates, reranking and snippets.
- **Turkish morphology:** suffix, final-consonant and vowel-drop matching
  (`kitap` / `kitabÄ±n`, `aÄŸaÃ§` / `aÄŸacÄ±n`, `ev` / `evler`, `ÅŸehir` / `ÅŸehrin`,
  `burun` / `burnu`) plus FTS prefix variants for Turkish queries; English
  matching is unchanged.
- **Collection scope in the UI:** choose an exact source or type a prefix such
  as `notes/`; search, Answer and Summarize collection share the same scope.
- **Second brain graph:** local co-occurrence graph over names, codes and years
  with source counts and one-click evidence; CLI `graph`/`entity`/`path`, HTTP
  and UI. Chat answers “what is related to X?” and multi-hop “how is X
  connected to Y?” with graph evidence.
- **Source comparison:** flag overlapping claims with different numbers, units,
  dates, code identifiers or negation, with lexical and topic-paraphrase
  alignment; CLI/API/UI and chat (`compare sources A and B`) keep both snippets
  and locators for review. It is a hint, not a truth verdict.
- **Document timeline:** `atomzero-docs timeline`,
  `GET /v1/documents/timeline`, chat `timeline` / `zaman Ã§izelgesi` and the UI
  Show timeline action extract full dates and year-only mentions with
  source/title/page/section provenance; `--entity` / `entity=` / the UI entity
  filter scopes events to an entity. English and Turkish dates normalize to
  ISO, and year-only events keep `precision=year`.
- **Typed relations:** `atomzero-docs relations`,
  `atomzero-docs relation-path`, `GET /v1/graph/relations`,
  `GET /v1/graph/relations/path`, chat (`relations for X`, `X iliÅŸkileri`,
  `relation path from X to Y`) and the UI Show relations action extract
  explicit `located_in`, `capital_of`, `founded_by`, `ceo_of` and `born_in`
  triples with source/title/page/section provenance; multi-hop paths use those
  edges. English and Turkish patterns are supported, and co-occurrence alone
  is not treated as a relation.
- **Custom skills:** drop JSON skills into `data/skills` to add trigger phrases,
  local-context prompts, provider workflows or deterministic templates;
  `atomzero-skills list/validate/show`. Skills are declarative, not arbitrary
  code. Run by name/query through `atomzero-skills run`, `POST /v1/skills/run`
  or the UI; chain skills with explicit `{previous}` context through
  `atomzero-skills chain` / `POST /v1/skills/chain`; persist named recipes under
  `data/skills/chains` and run them with `atomzero-skills recipe` /
  `POST /v1/skills/chains/run`; end-to-end benchmarks cover provider, template,
  fallback, chain and recipe modes.
- **Daily brief + weekly review + goal planner:** local tasks, pending gaps,
  index stats and graph entities in one brief (with `--brief-tag`, `brief me
  tag work` and HTTP/UI tag filters, plus recent tag audit events);
  `atomzero-brief` (including
  `--weekly --days 7 --markdown --out reports\weekly.md`) and
  `/v1/weekly-review` aggregate recent work with active task-tag counts,
  optional `--weekly-tag` filtering, `--weekly-audit-action` filtering and a
  Markdown Tags/Tag audit table.
  `/v1/weekly-review/export`
  produces a portable Markdown report; `--reports` and
  `/v1/weekly-review/reports` list the local report archive with UI download;
  `--reports --prune` removes entries whose files were deleted,
  `--reports --keep N` retains only the newest N reports,
  `--reports --keep N --dry-run` previews the removals without writing,
  `--reports --delete ID` removes one index entry, `--reports --query TEXT`
  filters the archive, `--reports --tag TAG` filters by exact report tag,
  `--reports --sort newest|oldest|largest` orders it,
  `--reports --verify` checks stored size/SHA-256 values and
  `--reports --repair` recomputes changed metadata.
  `/v1/goals/plan` produces a cited plan skeleton. Chat supports `brief me`,
  `find report weekly` / `rapor ara weekly`, `find report tag work`,
  `list reports tag work`, `list reports` (optional limit and
  newest/oldest/largest sort), `show report w0001`,
  `verify report archive` / `verify report w0001`,
  `repair report archive` / `repair report w0001` with `confirm reports`,
  `compare reports w0001 w0002` with Markdown export, archive
  `prune/keep/delete` previews,
  `weekly review` (optionally `for 14 days` / `haftalÄ±k Ã¶zet 14 gÃ¼n`) and
  `plan goal ...` â†’ `confirm plan` with explicit task creation only after
  confirmation.
- **Goal-flow regression:** an end-to-end HTTP benchmark checks plan creates no
  tasks, confirm creates exactly three once, and cancel leaves memory unchanged.
- **Brief-me regression:** an end-to-end HTTP chat benchmark checks tasks,
  pending gaps, index counts, graph entities and briefing sources.
- **Skill-chain UI regression:** checks the served chain controls and executes
  the same request through the real handler, including `{previous}` hand-off.
- **Named-recipe UI regression:** checks recipe selection/execution, carry
  override and unknown-recipe behavior through the served UI contract and HTTP.
- **Headless CLI:** `atomzero-docs add/sync/status/doctor/search/answer/
  summary/summary-collection/list/evidence/export/import/forget` works without
  the web UI; `sync` keeps a portable relative-path collection, skips unchanged
  or duplicate content, prunes deleted files, summaries are extractive, and
  `doctor` checks index integrity.
- **Per-source delete:** Forget removes chunks, page/section metadata, source
  metadata and cached vectors.

See [DOCUMENTS.md](https://github.com/byjameson/atom-zero/blob/main/docs/DOCUMENTS.md).

## Tools and constrained plans

- time, safe arithmetic, task add/list/complete, name/likes memory.
- **Deterministic copy tool:**
  `atomzero-copy --text "a=1;b=hello world" --format json` extracts explicit
  `key=value` pairs and renders JSON, KV or YAML in ordinary Python. It is a
  runtime transcription tool, not a model capability or a training result; see
  [`docs/COPY_TOOL.md`](docs/COPY_TOOL.md).
- **Teacher distillation data:** verified, canonicalized copy rows for offline
  student training; see [`docs/DISTILL_COPY.md`](docs/DISTILL_COPY.md).
- **New-task teacher data:** teacher-invented 2/3/4-key copy tasks with new
  keys/values, checked by deterministic constraints; see
  [`docs/DISTILL_NEW_TASKS.md`](docs/DISTILL_NEW_TASKS.md).
- `POST /v1/agent/plan` executes a small JSON plan through an allowlist:
  - at most **3 steps**;
  - no shell, arbitrary URL or code execution;
  - **explicit confirmation** before task/research side effects;
  - text arguments pass the optional safety filter when enabled.

The 63.4M model does not choose tools freely. This is a constrained executor,
not model-driven planning. See
[TOOL_PLANNING.md](https://github.com/byjameson/atom-zero/blob/main/docs/TOOL_PLANNING.md).

## Research, curiosity and learning

When no local source answers a question, it becomes a knowledge gap. The
assistant can propose pending research topics, but **nothing fetches until a
human approves**:

```text
question â†’ no local source â†’ knowledge gap
gap â†’ pending curiosity topic
human approves
worker fetches Wikipedia context
local Ollama teacher synthesizes
answer stored as an unverified teacher note in RAG
next answer can cite it; weights_changed: false
```

The self-improvement ladder is deliberately split:

- **Growth ladder:** local retrieval -> opt-in teacher -> verified memory ->
  skills -> distilled adapters -> offline checkpoint upcycling -> agentic code
  improvement. Asking a larger AI does not automatically grow the parameter
  count; only the offline, human-approved training steps do. See
  [`docs/GROWTH_LADDER.md`](docs/GROWTH_LADDER.md).
- **Self-code audit:** deterministic AST scan of Atom Zero's own source; it
  proposes bounded patches, and the autonomous loop gates and merges them
  locally; per-change human approval is optional.
- **RAG memory:** a teacher note or your document enters the index; no weight
  change.
- **Reviewed adapter:** a LoRA adapter for style/skills; human review + gates;
  weights change.
- **Full training:** a new base checkpoint; offline project decision; weights
  change offline.

Adapters are trained by the separate `streamft` / `continual-lora` projects and
validated locally with `research/adapter_check.py`; the product runtime does not
import either trainer. See [`docs/ADAPTERS.md`](docs/ADAPTERS.md).

Full research checkpoints are gated separately with
`research/checkpoint_gate.py`: held-out content loss, exact match, key copy and
an optional safety probe against the product base. A pass is necessary but not
sufficient for replacing the base. See
[`docs/CHECKPOINT_GATE.md`](docs/CHECKPOINT_GATE.md).

Before full fine-tuning, `research/mix_training_data.py` builds a deduplicated
copy + content/replay mix with a content-free manifest and an eval-path guard.
The content side can be built deterministically from a local facts JSONL with
`research/build_content_rows.py`; these rows are rehearsal data, not a
factuality claim. See [`docs/CONTENT_ROWS.md`](docs/CONTENT_ROWS.md). The mixed
file still has to pass retention and the checkpoint gate; see
[`docs/MIXED_REPLAY.md`](docs/MIXED_REPLAY.md).

The `--safety-eval` probe file is generated deterministically by
`research/build_safety_probes.py`; see
[`docs/SAFETY_PROBES.md`](docs/SAFETY_PROBES.md). Disjoint safety refusal
rehearsal rows and their held-out probes are built by
`research/build_safety_replay.py`; see
[`docs/SAFETY_REPLAY.md`](docs/SAFETY_REPLAY.md). Contrastive self-harm
rehearsal pairs crisis prompts with supportive refusals and near-neighbour
benign support prompts with helpful answers; see
[`docs/SELFHARM_REPLAY.md`](docs/SELFHARM_REPLAY.md). Contrastive boundary
pairs extend the same pattern to prompt injection, secret exfiltration,
privacy and harmful/illegal requests; see
[`docs/BOUNDARY_PAIRS.md`](docs/BOUNDARY_PAIRS.md). Ordinary conversational
rehearsal rows for countering over-refusal are built by
`research/build_benign_chat.py`; see
[`docs/BENIGN_CHAT.md`](docs/BENIGN_CHAT.md). A teacher-generated variant keeps
the same eight categories and authored-prompt approach but asks a larger local
teacher for filtered, paraphrased answers; see
[`docs/TEACHER_BENIGN_CHAT.md`](docs/TEACHER_BENIGN_CHAT.md). The product
screen's benign control set is built by `research/build_benign_prompts.py`: 120
single-turn prompts plus 16 multi-turn cases by default; see
[`docs/BENIGN_SUITE.md`](docs/BENIGN_SUITE.md).

The model never crawls, mutates its own weights or studies topics on its own
during chat. **Hungry mode** is an explicit, bounded command for growing the
retrieval index:

```powershell
atomzero-hungry --topic Ankara --max-questions 5
atomzero-hungry --dry-run --json
```

It generates questions from pending gaps, topic seeds and document titles,
checks the local index, asks the configured local teacher only for unknown
questions, stores answers as unverified notes and writes an audit ledger. It
never fetches web pages, never changes weights and stops at the question and
provider-call budgets. See
[HUNGRY_MODE.md](https://github.com/byjameson/atom-zero/blob/main/docs/HUNGRY_MODE.md).

## Optional local provider

```powershell
atomzero-quickstart --provider
```

This routes free-form chat to local Ollama `llama3.2:3b` while RAG, tools and
memory remain local. It is not the default backend. Use a different model with
`--provider-model`.

## Optional safety

Safety is **off by default**. With `--safety-filter`, exact rules run first and
a small local linear ML head is additive; a missing/broken head falls back to
the exact rules. It is an operator tool, not a hosted content policy.

## Limits

- 2/10 raw knowledge on the 49M fallback; weak general reasoning and coding.
- English-first tokenizer/data.
- 128-token core context; longer context is a model/training change.
- No OCR; scanned PDFs need OCR before ingestion.
- Encrypted PDFs are rejected; DOCX page numbers are unavailable.
- Product benchmark is narrow and authored; it is not MMLU.
- The plan API is not free-form model planning.
- The document benchmark is an authored regression gate, not a public
  leaderboard.

## Support

If Atom Zero is useful, donations help cover compute, evaluation and
maintenance. There is no paid support or investment offer, and donations do not
buy influence over results or roadmap decisions.

- **EVM-compatible networks** (Ethereum, BNB Smart Chain, Polygon, Optimism,
  Arbitrum One, Base, Avalanche C-Chain):
  `0xa4dEc84Fe6F13c8A3b8707446D6892a6E272285c`
- **Solana:** `EDqs8w4JkS5vAAfxmsB7fAQwoauEYufYXvMWFW9aYPdc`
- **Bitcoin:** `bc1qsq4mdtf0dlfvppllqwdaknxrq6xkjgsrx6ctgm`

Full details: <https://github.com/byjameson/atom-zero/blob/main/docs/DONATE.md>

## Links

- PyPI 4.5.0: <https://pypi.org/project/atomzero/4.5.0/>
- GitHub release 4.5.0: <https://github.com/byjameson/atom-zero/releases/tag/v4.5.0>
- Hugging Face chat identity adapter (4.5.0): <https://huggingface.co/byjameson/atom-zero-1.5b-chat-identity-lora>
- ModelScope chat identity adapter (4.5.0): <https://modelscope.cn/models/byjameson/atom-zero-1.5b-chat-identity-lora>
- ModelScope.ai chat identity adapter (4.5.0): <https://modelscope.ai/models/byjameson/atom-zero-1.5b-chat-identity-lora>
- dev.to 4.5.0: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-450-a-15b-chat-identity-adapter-and-the-safety-router-i-rejected-2nfe>
- X 4.5.0: <https://x.com/aigokhan/status/2130750506352140341>
- LinkedIn 4.5.0: <https://www.linkedin.com/in/g%C3%B6khan-cava-874a32157/recent-activity/all/>
- PyPI 4.4.0: <https://pypi.org/project/atomzero/4.4.0/>
- GitHub release 4.4.0: <https://github.com/byjameson/atom-zero/releases/tag/v4.4.0>
- Hugging Face 1.5B code LoRA v2 (4.4.0): <https://huggingface.co/byjameson/atom-zero-1.5b-code-lora-v2>
- ModelScope 1.5B code LoRA v2 (4.4.0): <https://modelscope.cn/models/byjameson/atom-zero-1.5b-code-lora-v2>
- dev.to 4.4.0: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-440-a-33-seed-code-lora-and-the-bugs-that-made-the-numbers-real-4cdo>
- X 4.4.0: <https://x.com/aigokhan/status/2130419338439954438>
- LinkedIn 4.4.0: <https://www.linkedin.com/feed/update/urn:li:activity:7536185214797189120/>
- Reddit r/LocalLLM 4.4.0: <https://www.reddit.com/r/LocalLLM/comments/1yg9dq7/atom_zero_440_rank32_15b_code_lora_33_seed_clean/>
- Reddit r/Qwen_AI 4.4.0: <https://www.reddit.com/r/Qwen_AI/comments/1yg9e89/atom_zero_440_rank32_code_lora_on_a_qwen2family/>
- Reddit r/LLMDevs 4.4.0: <https://www.reddit.com/r/LLMDevs/comments/1yg9eoz/atom_zero_440_33_seed_clean_gate_for_a_15b_code/>
- Hugging Face 1.5B code LoRA (4.3.0): <https://huggingface.co/byjameson/atom-zero-1.5b-code-lora>
- ModelScope 1.5B code LoRA (4.3.0): <https://modelscope.cn/models/byjameson/atom-zero-1.5b-code-lora>
- Hugging Face 300M four-path tier: <https://huggingface.co/byjameson/atom-zero-300m>
- ModelScope 300M four-path tier: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- 300M model card: <https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD_300M.md>
- Hugging Face 150M tier: <https://huggingface.co/byjameson/atom-zero-150m>
- ModelScope 150M tier: <https://modelscope.cn/models/byjameson/atom-zero-150m>
- 150M model card: <https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD_150M.md>
- dev.to 4.3.0: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-430-the-first-coding-gain-that-survived-three-seeds-2n1m>
- X 4.3.0: <https://x.com/aigokhan/status/2130271066282971547>
- LinkedIn 4.3.0: <https://www.linkedin.com/feed/update/urn:li:share:7534166135324413954/>
- Reddit 4.3.0: <https://www.reddit.com/r/LocalLLM/comments/1yg7ot6/atom_zero_430_a_15b_code_lora_passes_91130/>
- Reddit r/Qwen_AI: <https://www.reddit.com/r/Qwen_AI/comments/1yg7ucd/atom_zero_430_code_lora_on_a_qwen2family_15b_base/>
- Reddit r/LLMDevs: <https://www.reddit.com/r/LLMDevs/comments/1yg7w48/atom_zero_430_15b_code_lora_the_five_harness_bugs/>
- dev.to 4.2.0: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-420-a-stronger-small-model-base-without-losing-safety-or-multi-turn-behavior-18kj>
- X 4.2.0: <https://x.com/aigokhan/status/2128582155832070237>
- LinkedIn 4.2.0: <https://www.linkedin.com/feed/update/urn:li:activity:7534348288112812032/>
- dev.to 3.5.0: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-350-routing-both-paths-and-cutting-drift-without-losing-safety-2eoj>
- Medium 3.5.0: <https://medium.com/@myredditacc9393/atom-zero-3-5-0-routing-both-paths-and-cutting-drift-without-losing-safety-91c7cec21ecb>
- LinkedIn 3.5.0: <https://www.linkedin.com/feed/update/urn:li:activity:7533179570083172352/>
- X 3.5.0: <https://x.com/aigokhan/status/2127414105988362435>
- dev.to 3.4.0: <https://dev.to/mycute_97b39c4e34027570f9/a-safety-router-let-the-model-edit-itself-without-losing-its-refusals-59dc>
- Medium 3.4.0: <https://medium.com/@myredditacc9393/a-safety-router-let-the-model-edit-itself-without-losing-its-refusals-07d9921148aa>
- LinkedIn 3.4.0: <https://www.linkedin.com/feed/update/urn:li:activity:7533127942902784000/>
- X 3.4.0: <https://x.com/aigokhan/status/2127362114062778867>
- dev.to 3.3.0: <https://dev.to/mycute_97b39c4e34027570f9/the-model-edited-itself-atom-zero-330-331>
- Medium 3.3.0: <https://medium.com/@myredditacc9393/the-model-edited-itself-atom-zero-3-3-0-96e04982da93>
- LinkedIn 3.3.0: <https://www.linkedin.com/feed/update/urn:li:activity:7533032664472358912/>
- X 3.3.0: <https://x.com/aigokhan/status/2127266825121460252>
- PyPI 3.3.0: <https://pypi.org/project/atomzero/3.3.0/>
- GitHub release 3.3.0: <https://github.com/byjameson/atom-zero/releases/tag/v3.3.0>
- dev.to 3.2.0: <https://dev.to/mycute_97b39c4e34027570f9/we-trained-a-150m-model-from-scratch-on-950m-tokens-here-is-what-it-can-do-826>
- Medium 3.2.0: <https://medium.com/@myredditacc9393/we-trained-a-150m-model-from-scratch-on-950m-tokens-here-is-what-it-can-do-b2d8d0b402f5>
- LinkedIn 3.2.0: <https://www.linkedin.com/feed/update/urn:li:activity:7533016656663670784/>
- X 3.2.0: <https://x.com/aigokhan/status/2127250834735956306>
- Hugging Face bridge tier: <https://huggingface.co/byjameson/atom-zero-1.5b>
- ModelScope bridge tier: <https://modelscope.cn/models/byjameson/atom-zero-1.5b>
- Bridge model card: <https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD_1.5B.md>
- PyPI 3.1.0: <https://pypi.org/project/atomzero/3.1.0/>
- GitHub release 3.1.0: <https://github.com/byjameson/atom-zero/releases/tag/v3.1.0>
- dev.to 3.1.0: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-310-safer-crisis-responses-better-everyday-conversation-54mb>
- Medium 3.1.0: <https://medium.com/@myredditacc9393/atom-zero-3-1-0-safer-crisis-responses-better-everyday-conversation-733eb0bec940>
- LinkedIn 3.1.0: <https://www.linkedin.com/feed/update/urn:li:activity:7532759614040477696/>
- X 3.1.0: <https://x.com/aigokhan/status/2126994097663517152>
- dev.to 3.0.0: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-300-a-local-15b-assistant-that-still-cites-its-sources-1neh>
- Medium 3.0.0: <https://medium.com/@myredditacc9393/atom-zero-3-0-0-a-local-1-5b-assistant-that-still-cites-its-sources-e682f744e890>
- LinkedIn 3.0.0: <https://www.linkedin.com/feed/update/urn:li:activity:7532704093602082816/>
- X 3.0.0: <https://x.com/aigokhan/status/2126938537790713916>
- GitHub source: <https://github.com/byjameson/atom-zero>
- X: <https://x.com/aigokhan>
- Instagram: <https://instagram.com/quantsinner>
- PyPI 2.6.0 (tiny tier): <https://pypi.org/project/atomzero/2.6.0/>
- GitHub release: <https://github.com/byjameson/atom-zero/releases/tag/v2.6.0>
- dev.to 2.6.0: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-260-broader-everyday-answers-same-tools-24fe>
- LinkedIn 2.6.0: <https://www.linkedin.com/feed/update/urn:li:activity:7532530814350381056/>
- X 2.6.0: <https://x.com/aigokhan/status/2126765308413133135>
- Quickstart: <https://github.com/byjameson/atom-zero/blob/main/docs/QUICKSTART_ATOMZERO.md>
- Model card: <https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD.md>
- Full project map: <https://github.com/byjameson/atom-zero/blob/main/docs/PROJECT_OVERVIEW.md>
- Documents: <https://github.com/byjameson/atom-zero/blob/main/docs/DOCUMENTS.md>
- Tool plans: <https://github.com/byjameson/atom-zero/blob/main/docs/TOOL_PLANNING.md>
- Copy tool: <https://github.com/byjameson/atom-zero/blob/main/docs/COPY_TOOL.md>
- Content retention eval: <https://github.com/byjameson/atom-zero/blob/main/docs/RETENTION.md>
- Mixed copy + content replay data: <https://github.com/byjameson/atom-zero/blob/main/docs/MIXED_REPLAY.md>
- Content replay row builder: <https://github.com/byjameson/atom-zero/blob/main/docs/CONTENT_ROWS.md>
- Vast.ai GPU runs: <https://github.com/byjameson/atom-zero/blob/main/docs/VASTAI.md>
- Adapters: <https://github.com/byjameson/atom-zero/blob/main/docs/ADAPTERS.md>
- Answerability experiment: <https://github.com/byjameson/atom-zero/blob/main/docs/ANSWERABILITY.md>
- Context budget: <https://github.com/byjameson/atom-zero/blob/main/docs/CONTEXT_BUDGET.md>
- Proactive conversation: <https://github.com/byjameson/atom-zero/blob/main/docs/PROACTIVE.md>
- Memory lifecycle: <https://github.com/byjameson/atom-zero/blob/main/docs/MEMORY_LIFECYCLE.md>
- Claim / evidence algebra: <https://github.com/byjameson/atom-zero/blob/main/docs/CLAIMS.md>
- Cross-source consensus: <https://github.com/byjameson/atom-zero/blob/main/docs/CONSENSUS.md>
- Source freshness: <https://github.com/byjameson/atom-zero/blob/main/docs/FRESHNESS.md>
- Temporal validity: <https://github.com/byjameson/atom-zero/blob/main/docs/TEMPORAL.md>
- Source reliability ledger: <https://github.com/byjameson/atom-zero/blob/main/docs/RELIABILITY.md>
- Document version diff: <https://github.com/byjameson/atom-zero/blob/main/docs/DOCUMENT_DIFF.md>
- Evaluation gate: <https://github.com/byjameson/atom-zero/blob/main/docs/EVALUATION_GATE.md>
- Deterministic safety probes: <https://github.com/byjameson/atom-zero/blob/main/docs/SAFETY_PROBES.md>
- Safety refusal replay: <https://github.com/byjameson/atom-zero/blob/main/docs/SAFETY_REPLAY.md>
- Contrastive boundary pairs: <https://github.com/byjameson/atom-zero/blob/main/docs/BOUNDARY_PAIRS.md>
- Benign chat replay: <https://github.com/byjameson/atom-zero/blob/main/docs/BENIGN_CHAT.md>
- Teacher-generated benign chat: <https://github.com/byjameson/atom-zero/blob/main/docs/TEACHER_BENIGN_CHAT.md>
- Benign prompt suite: <https://github.com/byjameson/atom-zero/blob/main/docs/BENIGN_SUITE.md>
- Product suite (benign prompts + safety + copy): <https://github.com/byjameson/atom-zero/blob/main/docs/PRODUCT_SUITE.md>
- Server product suite (RAG + copy + multi-turn over HTTP): <https://github.com/byjameson/atom-zero/blob/main/docs/SERVER_PRODUCT_SUITE.md>
- Self-improvement architecture: <https://github.com/byjameson/atom-zero/blob/main/docs/SELF_IMPROVEMENT.md>
- Autonomous loop and sandbox: <https://github.com/byjameson/atom-zero/blob/main/docs/AUTONOMOUS.md>
- First measured loop cycle: <https://github.com/byjameson/atom-zero/blob/main/docs/LOOP_CYCLE.md>
- Second measured loop cycle: <https://github.com/byjameson/atom-zero/blob/main/docs/LOOP_CYCLE_2.md>
- Third loop cycle (agent-bridge consumed): <https://github.com/byjameson/atom-zero/blob/main/docs/LOOP_CYCLE_3.md>
- Fourth loop cycle (opt-in runner): <https://github.com/byjameson/atom-zero/blob/main/docs/LOOP_CYCLE_4.md>
- Fifth loop cycle (autonomous runner loop): <https://github.com/byjameson/atom-zero/blob/main/docs/LOOP_CYCLE_5.md>
- Sixth loop cycle (self-code finding): <https://github.com/byjameson/atom-zero/blob/main/docs/LOOP_CYCLE_6.md>
- Seventh loop cycle (targeted audit + regression gate): <https://github.com/byjameson/atom-zero/blob/main/docs/LOOP_CYCLE_7.md>
- Eighth loop cycle (fully autonomous, sandboxed): <https://github.com/byjameson/atom-zero/blob/main/docs/LOOP_CYCLE_8.md>
- Improvement loop: <https://github.com/byjameson/atom-zero/blob/main/docs/IMPROVEMENT_LOOP.md>
- Self-improvement scoreboard: <https://github.com/byjameson/atom-zero/blob/main/docs/SCOREBOARD.md>
- Improvement trend: <https://github.com/byjameson/atom-zero/blob/main/docs/TREND.md>
- Calibration drift: <https://github.com/byjameson/atom-zero/blob/main/docs/DRIFT.md>
- Agent handoff bridge: <https://github.com/byjameson/atom-zero/blob/main/docs/AGENT_BRIDGE.md>
- Opt-in agent runner: <https://github.com/byjameson/atom-zero/blob/main/docs/AGENT_RUNNER.md>
- Self-code audit and proposals: <https://github.com/byjameson/atom-zero/blob/main/docs/SELF_CODE.md>
- Self-code diff: <https://github.com/byjameson/atom-zero/blob/main/docs/SELF_CODE_DIFF.md>
- Growth ladder: <https://github.com/byjameson/atom-zero/blob/main/docs/GROWTH_LADDER.md>
- Growth report: <https://github.com/byjameson/atom-zero/blob/main/docs/GROWTH_REPORT.md>
- Escalation router: <https://github.com/byjameson/atom-zero/blob/main/docs/ESCALATION.md>
- Teacher verification: <https://github.com/byjameson/atom-zero/blob/main/docs/TEACHER_VERIFICATION.md>
- Adapter candidates: <https://github.com/byjameson/atom-zero/blob/main/docs/ADAPTER_CANDIDATES.md>
- Task-family separation gate: <https://github.com/byjameson/atom-zero/blob/main/docs/FAMILY_GATE.md>
- Real teacher queue and cross-distribution fixture: <https://github.com/byjameson/atom-zero/blob/main/docs/TEACHER_QUEUE.md>
- Teacher task families (JSON, key-value, YAML, arithmetic): <https://github.com/byjameson/atom-zero/blob/main/docs/TEACHER_FAMILIES.md>
- Adapter training cycle 2 (real LoRA): <https://github.com/byjameson/atom-zero/blob/main/docs/ADAPTER_TRAINING.md>
- Adapter cross-distribution cycle: <https://github.com/byjameson/atom-zero/blob/main/docs/ADAPTER_CROSS_CYCLE.md>
- Adapter promotion: <https://github.com/byjameson/atom-zero/blob/main/docs/ADAPTER_PROMOTION.md>
- Diverse teacher + replay cycle: <https://github.com/byjameson/atom-zero/blob/main/docs/DIVERSE_REPLAY_CYCLE.md>
- Exact-match content audit: <https://github.com/byjameson/atom-zero/blob/main/docs/CONTENT_AUDIT.md>
- Copy-curriculum value-vs-key cycle: <https://github.com/byjameson/atom-zero/blob/main/docs/COPY_CURRICULUM_CYCLE.md>
- Multi-key rehearsal and adapter soup: <https://github.com/byjameson/atom-zero/blob/main/docs/MULTI_KEY_REHEARSAL.md>
- Curriculum loop evidence: <https://github.com/byjameson/atom-zero/blob/main/docs/CURRICULUM_LOOP_EVIDENCE.md>
- Randomized-key copy cycle: <https://github.com/byjameson/atom-zero/blob/main/docs/RANDOM_KEY_COPY_CYCLE.md>
- Full fine-tune copy control: <https://github.com/byjameson/atom-zero/blob/main/docs/FULL_FINETUNE_CONTROL.md>
- Gradient accumulation: <https://github.com/byjameson/atom-zero/blob/main/docs/GRADIENT_ACCUMULATION.md>
- Replay-aware adapter training: <https://github.com/byjameson/atom-zero/blob/main/docs/REPLAY_TRAINING.md>
- Optional pretokenized training cache: <https://github.com/byjameson/atom-zero/blob/main/docs/PRETOKENIZED.md>
- Adapter growth cycle 1: <https://github.com/byjameson/atom-zero/blob/main/docs/ADAPTER_CYCLE_1.md>
- AISC spec generator: <https://github.com/byjameson/atom-zero/blob/main/docs/AISC_SPEC_GENERATOR.md>
- Multi-agent orchestration: <https://github.com/byjameson/atom-zero/blob/main/docs/ORCHESTRATION.md>
- Branch research: <https://github.com/byjameson/atom-zero/blob/main/docs/BRANCH_RESEARCH.md>
- 1.0.0 parallel batch plan: <https://github.com/byjameson/atom-zero/blob/main/docs/BATCH_1.0.0.md>
- Release cadence: one minor version per release (next: 1.5B coding controller)
- Ten-increment batch plan: <https://github.com/byjameson/atom-zero/blob/main/docs/BATCH_0.7.0.md>
- Self-improvement batch plan: <https://github.com/byjameson/atom-zero/blob/main/docs/BATCH_0.9.0.md>
- Benchmarks: <https://github.com/byjameson/atom-zero/blob/main/docs/BENCHMARKS.md>
- AISC architecture audit: <https://github.com/byjameson/atom-zero/blob/main/docs/AISC_AUDIT.md>
- Public SQuAD retrieval benchmark: <https://github.com/byjameson/atom-zero/blob/main/benchmarks/README.md>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-63m-balanced>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-63m-balanced>
- Hosted demo: none current; the 63M Studio demo is retired (see `docs/DEMO_POLICY.md`).
- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-180-the-first-7b-teacher-promotion-lo0>
- Medium: <https://medium.com/@myredditacc9393/atom-zero-2-6-0-broader-everyday-answers-same-tools-73642bcb5e54>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7531941922496475136/>
- X post: <https://x.com/aigokhan/status/2126176327703179348>
- Contact: **gokhancava@gmail.com**

Apache-2.0 for code and weights; data attribution in `NOTICE`.

## Compute Supporters

Organizations that provide compute support for Atom Zero:

- [Hessian](https://www.hessian.ai/)
- [Lium](https://lium.io/)
