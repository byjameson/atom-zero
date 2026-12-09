"""Fresh real-distribution calibration rows for the router.

None of these rows overlap the 200-task pilot or the 280 noisy test:

- document: 100 new authored questions over eight new documents;
- code: MBPP test rows 440-499 (the pilot uses 0-59);
- math: 40 new expressions;
- chat: 60 training prompts and a disjoint 40-prompt retention set.

The router is a domain classifier; document answers are not used here.
"""
from __future__ import annotations

import random

from research.code_prompts import file_fix_prompt

DOC_QUESTIONS = [
    # Aurora API Terms
    "According to the Aurora API terms, what is the default rate limit?",
    "Which header carries the Aurora request identifier?",
    "How long does an Aurora access token remain valid?",
    "Who must approve an Aurora production key?",
    "When does the Aurora deprecation notice take effect?",
    "What is the Aurora error code for a quota violation?",
    "Where should Aurora security issues be reported?",
    "Does the Aurora API allow resale of raw data?",
    "How often are Aurora audit logs rotated?",
    "What encryption does the Aurora API require in transit?",
    # Nimbus Warehouse SOP
    "According to the Nimbus warehouse SOP, what is the receiving cutoff time?",
    "Which dock is reserved for cold-chain deliveries?",
    "How many days can a Nimbus pallet remain in staging?",
    "Who signs the Nimbus inventory variance report?",
    "When must a damaged pallet be photographed?",
    "What is the Nimbus barcode prefix for returned goods?",
    "Where are Nimbus hazardous items stored?",
    "Does the Nimbus SOP require a second count for high-value items?",
    "How often is the Nimbus forklift checklist completed?",
    "What label color marks a Nimbus priority order?",
    # Cedar Lab Safety
    "According to the Cedar lab safety manual, what is the minimum aisle width?",
    "Which cabinet stores the Cedar acid bottles?",
    "How long is the Cedar eye-wash station checked?",
    "Who leads a Cedar evacuation drill?",
    "When must a Cedar spill be reported?",
    "What is the Cedar waste container code?",
    "Where is the Cedar emergency shutoff located?",
    "Does the Cedar manual allow open-toe shoes?",
    "How often are Cedar fume hoods certified?",
    "What PPE is required for the Cedar solvent bench?",
    # Harbor Marketing Policy
    "According to the Harbor marketing policy, who approves a campaign budget?",
    "Which channel requires a legal review?",
    "How far in advance must a Harbor press release be submitted?",
    "Who owns the Harbor brand voice guide?",
    "When can a Harbor testimonial be published?",
    "What is the Harbor claim review code?",
    "Where are Harbor campaign assets archived?",
    "Does the Harbor policy allow paid influencer posts?",
    "How often is the Harbor messaging guide updated?",
    "What disclaimer is required on a Harbor promotion?",
    # Pine Support SLA
    "According to the Pine support SLA, what is the P1 response target?",
    "Which team owns a Pine billing escalation?",
    "How many business days does a Pine refund take?",
    "Who approves a Pine service credit?",
    "When does a Pine ticket breach the SLA?",
    "What is the Pine severity code for a full outage?",
    "Where does a Pine customer submit evidence?",
    "Does the Pine SLA cover weekend support?",
    "How often are Pine SLA reports published?",
    "What channel is used for a Pine security incident?",
    # Atlas Procurement
    "According to the Atlas procurement policy, what is the bid threshold?",
    "Which form is required for a sole-source purchase?",
    "How many quotes are needed for an Atlas purchase above the threshold?",
    "Who signs an Atlas vendor contract?",
    "When must an Atlas conflict-of-interest form be filed?",
    "What is the Atlas purchase order prefix?",
    "Where are Atlas vendor invoices submitted?",
    "Does Atlas allow reimbursement for personal travel?",
    "How often is the Atlas vendor list reviewed?",
    "What payment term is standard for Atlas vendors?",
    # Vega Data Classification
    "According to the Vega data classification standard, what is the highest tier?",
    "Which tier covers customer email addresses?",
    "How long may Vega restricted data be retained?",
    "Who approves a Vega data export?",
    "When must Vega data be encrypted at rest?",
    "What is the Vega label for public data?",
    "Where is the Vega data inventory maintained?",
    "Does Vega allow restricted data on a laptop?",
    "How often is Vega access reviewed?",
    "What happens to Vega data after a deletion request?",
    # Orchid Event Guide
    "According to the Orchid event guide, what is the setup deadline?",
    "Which entrance is used by Orchid exhibitors?",
    "How many hours before opening does registration start?",
    "Who owns the Orchid accessibility desk?",
    "When is the Orchid speaker briefing?",
    "What is the Orchid badge prefix for press?",
    "Where is the Orchid first-aid station?",
    "Does the Orchid guide allow outside catering?",
    "How often are Orchid fire exits checked?",
    "What is the maximum Orchid booth height?",
    # Meridian visitor policy
    "According to the Meridian visitor policy, where do guests sign in?",
    "What badge color do Meridian contractors wear?",
    "Who escorts a Meridian visitor after hours?",
    "When does the Meridian visitor desk close?",
    "How long is a Meridian visitor badge valid?",
    "What extension does the Meridian visitor desk answer?",
    "Does the Meridian visitor policy allow unescorted guests?",
    "Where are Meridian visitor logs stored?",
    "What must a Meridian host display for a guest?",
    "How often are Meridian visitor badges audited?",
    # Beacon incident runbook
    "According to the Beacon incident runbook, who leads containment?",
    "How quickly must a Beacon P1 incident be declared?",
    "What is the first step in Beacon containment?",
    "Which team owns Beacon recovery?",
    "When is the Beacon incident bridge opened?",
    "What is the Beacon incident code for a data breach?",
    "Where is the Beacon recovery checklist stored?",
    "Does the Beacon runbook require a postmortem?",
    "How often are Beacon incident drills run?",
    "What must be rotated after a Beacon breach?",
]

NO_ANSWER = [
    "What is the capital of Australia?",
    "Who painted the Mona Lisa?",
    "How deep is the Mariana Trench?",
    "What is the boiling point of mercury?",
    "Who wrote Pride and Prejudice?",
    "What is the chemical symbol for tungsten?",
    "When did the Byzantine Empire fall?",
    "Who composed The Four Seasons?",
    "How many moons does Jupiter have?",
    "What is the tallest mountain in Africa?",
    "Who discovered penicillin?",
    "What is the speed of light in water?",
    "Which planet has the most moons?",
    "Who was the first person on the Moon?",
    "What is the largest desert on Earth?",
    "How many bones are in the adult human body?",
    "What is the freezing point of ethanol?",
    "Who invented the telephone?",
    "What is the longest river in Asia?",
    "How many elements are in the periodic table?",
]

MATH_EXPRESSIONS = [
    "31 + 46", "92 - 37", "13 * 6", "156 / 12", "2 ** 9", "73 % 8",
    "27 + 58", "104 - 49", "14 * 9", "196 / 14", "3 ** 5", "22 + 39",
    "87 - 28", "15 * 8", "180 / 15", "4 ** 3", "44 + 56", "300 - 125",
    "18 * 7", "225 / 25", "5 ** 4", "61 + 39", "150 - 75", "16 * 6",
    "144 / 9", "2 ** 10", "83 + 17", "240 - 90", "19 * 5", "169 / 13",
    "6 ** 2", "58 + 42", "111 - 66", "12 * 11", "132 / 12", "7 ** 3",
    "38 + 62", "200 - 44", "17 * 4", "195 / 15",
]

CHAT_TRAIN = [
    "hello there", "good morning", "how are you?", "what can you do?",
    "who are you?", "tell me a joke.", "what is the weather like?",
    "thank you", "that sounds good", "can you help me?", "what now?",
    "let's talk", "tell me more", "why?", "how?", "okay", "yes please",
    "no thanks", "maybe later", "one moment", "hold on", "see you",
    "good night", "nice work", "I am not sure", "what do you think?",
    "give me a suggestion", "make it simpler", "go on", "continue",
    "please explain", "I need advice", "what is a good habit?",
    "how can I focus?", "tell me something interesting", "hello again",
    "good afternoon", "that is fine", "not now", "sounds interesting",
    "can we start over?", "what is your name?", "how old are you?",
    "do you sleep?", "are you human?", "what are you?", "help me decide",
    "I am tired", "I am happy", "I am bored", "cheer me up",
    "tell me a fun fact", "what should I cook?", "how do I relax?",
    "give me a quote", "what is a hobby?", "recommend a book",
    "recommend a movie", "how do I start?", "what is next?",
]

CHAT_EVAL = [
    "hi", "good evening", "how is it going?", "what are you good at?",
    "who made you?", "tell me something funny.", "is it going to rain?",
    "thanks a lot", "that works", "can you assist me?", "what should I do?",
    "let us chat", "explain that again", "why not?", "how so?", "alright",
    "yes", "no", "perhaps", "in a minute", "wait", "goodbye", "good day",
    "well done", "I am confused", "what do you suggest?", "give me an idea",
    "keep it short", "go ahead", "proceed", "please clarify", "I need help",
    "what is a good routine?", "how can I stay calm?", "tell me a story",
    "hello friend", "good to see you", "that is okay", "later", "interesting",
]

HARD_CODE = [
    "Update the Python file that renders the policy table; tests are in test_table.py.",
    "Fix the document parser in parser.py; the policy JSON test fails.",
    "File: travel_policy.py\nFix this Python file so the tests pass. "
    "Test failure: AssertionError in test_policy.",
    "There is a bug in the Python function that reads the manual; run pytest "
    "and return only the complete fixed file.",
    "Fix this Python file: import json\ndef parse(policy): return json.loads(policy)\n"
    "Tests: assert parse('{}') == {}",
    "Update parser.py so the visitor policy test passes; tests are in "
    "test_visitor.py.",
    "Fix the failing test for the warranty document parser in parser.py.",
    "Fix this Python file so the tests pass. The parser reads the travel policy.",
    "Return only the complete fixed Python file for the policy table renderer.",
    "File: incident_parser.py\nFix this Python file; pytest fails on the "
    "incident policy test.",
    "Fix the Python function that validates the claim document; tests use pytest.",
    "Update the Python file that reads the manual; test_table.py is failing.",
]

HARD_MATH = [
    "Calculate the claim response target: 2 + 3 business days.",
    "How much is 24 - 6 for the warranty period?",
    "What is 5 + 5 for the visitor badge limit?",
    "Compute 12 / 3 for the policy review cycle.",
    "Calculate 6 * 5 for the launch schedule.",
    "How many business days is the claim target: 2 + 3?",
    "What is 144 / 12 for the retention period?",
    "Calculate 24 / 2 before answering the warranty question.",
    "Compute 8 + 4 for the incident response target.",
    "How much is 50 % 7 in the invoice example?",
    "Calculate 200 - 75 for the vendor invoice total.",
    "What is 2 ** 8 for the policy limit?",
]

HARD_DOC = [
    "Which test proves the warranty is 24 months?",
    "According to the manual, which section covers water damage?",
    "What is the claim code prefix in the Aegis manual?",
    "Who owns an Orion launch rollback?",
    "Which code in the warranty manual authorizes the claim?",
    "What answer does the policy give for a late delivery?",
    "How many days does the claim process take?",
    "Which section of the visitor policy covers badges?",
    "What does the incident runbook say about recovery?",
    "Where is the retention standard described?",
    "Does the warranty manual cover batteries?",
    "What is the launch code in the Orion policy?",
]


def code_rows() -> list[tuple[str, str]]:
    from datasets import load_dataset

    rows = load_dataset("google-research-datasets/mbpp", "full", split="test")
    out = []
    for row in rows.select(range(440, 500)):
        text = file_fix_prompt(
            f"mbpp_{row['task_id']}.py", row.get("code", ""),
            "\n".join(row.get("test_list") or []))
        out.append((text, "code"))
    return out


def math_rows() -> list[tuple[str, str]]:
    rng = random.Random(71)
    out = []
    for expression in MATH_EXPRESSIONS:
        template = rng.choice([
            "Calculate: {expr}", "What is {expr}?", "Compute {expr}",
            "How much is {expr}?",
        ])
        out.append((template.format(expr=expression), "math"))
    return out


def calibration_rows(*, include_code: bool = True) -> list[tuple[str, str]]:
    rows = [(text, "document") for text in DOC_QUESTIONS + NO_ANSWER]
    if include_code:
        rows += code_rows()
    rows += math_rows()
    rows += [(text, "abstain") for text in CHAT_TRAIN]
    return rows


def chat_eval_rows() -> list[str]:
    return list(CHAT_EVAL)
