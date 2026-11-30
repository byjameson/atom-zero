# The philosophy loop: questions that change the product

Atom Zero already has a self-edit loop for *implementations*. This document
defines a smaller, human-owned loop for *ends*: a standing set of questions
about what the product should be, each tied to a test or a decision. The point
is not to publish philosophy; the point is to stop shipping features whose
purpose we cannot state.

## Rules

1. **Values are human-owned.** The model may propose experiments and wording;
   it does not choose its own objectives, refusals or memory rules.
2. **Every question must operationalize.** If a question cannot become a
   probe, a dataset change, a runtime rule or an explicit "we accept this
   trade-off", it stays in the notebook and does not enter the roadmap.
3. **One question per cycle.** A monthly memo, one concrete experiment, one
   decision. No infinite introspection.
4. **No self-grading.** The model cannot be the only judge of whether it
   understands, is safe or is helpful. Human review and external probes stay
   in the loop.
5. **Negative results are kept.** A question that produces no measurable
   change is recorded as such.

## Standing questions

| # | question | current position | operational test | product decision |
|---|---|---|---|---|
| 1 | What does "understanding" mean for a 150M model? | Retrieval plus local paraphrase, not world knowledge | Paraphrase consistency, counterfactual recall, abstention calibration | Which claims the model card may make |
| 2 | When should it say "I don't know"? | When retrieval is empty or confidence is low | Calibration curve on answerable/unanswerable pairs | Abstention thresholds and UI wording |
| 3 | What should it remember, and what must it forget? | Explicit user facts only; exact Forget | Consent, deletion and leakage probes | Memory defaults and export format |
| 4 | Where is the line between a safe refusal and paternalism? | Refuse methods; allow lawful alternatives | Benign look-alike and false-refusal sets | Safety filter scope |
| 5 | Can a model cite without understanding? | Yes; citation is a retrieval property | Citation faithfulness and source-hit probes | How citations are presented |
| 6 | What does "self-improvement" mean when the gate is fixed? | Better candidates against a fixed gate, not a moving target | Candidate vs parent on the same rows | Stage-2 to stage-3 criteria |
| 7 | What is the unit of progress? | A gated release, not a demo | Release scorecard and regression suites | What counts as a 0.1 |
| 8 | Who is the product for? | A single local user who wants cited answers | Task completion on real document workflows | Which features get built |

## Cadence

- **Monthly:** pick one question, write a one-page memo with the current
  position and the cheapest experiment that could change it.
- **After the experiment:** record pass/fail/negative, update the table, and
  either change the product or close the question.
- **Every release:** re-read the table. If a release contradicts a stated
  position, either fix the release or change the position in public.

## Anti-patterns

- Philosophy as marketing copy with no test behind it.
- Letting the model write the values it will be judged against.
- Replacing a failing gate with a nicer narrative.
- Asking questions that only produce more questions.
- Anthropomorphizing: "the model wants" is never a technical explanation.

## First memo: understanding at 150M

**Question.** What can "understanding" mean for a 147M-parameter model trained
on 950M tokens?

**Position.** At this scale, understanding is best treated as *local
consistency*: the model can restate, transform and apply material that is in
front of it (prompt or retrieved context), but it does not hold a reliable
world model. The product should therefore claim grounded reading and dialogue,
not knowledge.

**Cheapest experiment.** A 30-row probe with three families:

1. **Paraphrase consistency:** ask the same question in three phrasings; the
   extracted answer should agree.
2. **Counterfactual context:** give a fact in the prompt, then ask a question
   that requires using it; then change the fact and ask again.
3. **Abstention:** ask questions whose answer is absent from the context; the
   model should say it does not know instead of inventing.

**Decision it can change.** Whether the model card says "document QA" or
"question answering", and whether the runtime shows a confidence/abstention
state. It does not change the release gate by itself; it changes the claim the
release is allowed to make.

**Status.** Open. The probe is a research suite, not a product gate; it should
run after 3.2.0 ships.
