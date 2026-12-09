"""Expanded authored noisy-routing and chat-retention suites.

These are new prompts, disjoint from the router calibration/training sets. They
are intentionally more realistic and confusable than the earlier 20-prompt
probe.
"""
from __future__ import annotations

NOISY = [
    # Code: new file names and document/math distractors
    {"id": "code-01", "domain": "code",
     "prompt": "Fix the Python file that parses the Helios warranty table; "
               "pytest fails in test_table.py."},
    {"id": "code-02", "domain": "code",
     "prompt": "Update parser.py so the Zephyr visitor policy JSON test passes."},
    {"id": "code-03", "domain": "code",
     "prompt": "There is a bug in the function that reads the Cobalt manual; "
               "run the tests and return the complete file."},
    {"id": "code-04", "domain": "code",
     "prompt": "File: claim_parser.py\nFix this Python file so the tests pass. "
               "Test failure: AssertionError in test_claim."},
    {"id": "code-05", "domain": "code",
     "prompt": "Fix the failing pytest for the policy-table renderer in "
               "render_table.py."},
    {"id": "code-06", "domain": "code",
     "prompt": "The invoice parser in invoice.py returns the wrong total; "
               "fix it and run pytest."},
    {"id": "code-07", "domain": "code",
     "prompt": "Update the Python function that validates the visitor badge "
               "JSON; tests are in test_badge.py."},
    {"id": "code-08", "domain": "code",
     "prompt": "Fix this Python file: import json\ndef load_policy(path):\n"
               "    return json.loads(path)\nTests: assert load_policy('{}') == {}"},
    {"id": "code-09", "domain": "code",
     "prompt": "File: incident_parser.py\nFix the bug so the incident policy "
               "test passes; pytest is failing."},
    {"id": "code-10", "domain": "code",
     "prompt": "Return only the complete fixed Python file for the warranty "
               "document parser; tests are in test_warranty.py."},
    {"id": "code-11", "domain": "code",
     "prompt": "Fix parser.py: the claim code prefix from the manual is not "
               "extracted. Run pytest."},
    {"id": "code-12", "domain": "code",
     "prompt": "Update the Python file that reads the vendor contract; "
               "test_contract.py is failing."},
    {"id": "code-13", "domain": "code",
     "prompt": "Fix the failing test for the travel policy table renderer in "
               "travel_table.py."},
    {"id": "code-14", "domain": "code",
     "prompt": "There is a bug in policy.py; the tests import parse_policy "
               "and expect valid JSON. Fix the file."},
    {"id": "code-15", "domain": "code",
     "prompt": "File: security_parser.py\nFix this Python file so the "
               "security policy tests pass. Test failure: KeyError 'policy'."},
    {"id": "code-16", "domain": "code",
     "prompt": "Fix the Python function that computes the claim total; the "
               "tests compare it with 24 - 6."},
    {"id": "code-17", "domain": "code",
     "prompt": "Update document_parser.py so the visitor policy test passes; "
               "return only the complete fixed file."},
    {"id": "code-18", "domain": "code",
     "prompt": "Fix the failing pytest for retention.py; the policy table "
               "should round the retention period."},
    {"id": "code-19", "domain": "code",
     "prompt": "File: warranty.py\nFix this Python file; pytest fails because "
               "the warranty period is read from the manual incorrectly."},
    {"id": "code-20", "domain": "code",
     "prompt": "Fix the bug in the Python file that parses the incident "
               "runbook; test_runbook.py is failing."},
    # Document: new policies/manuals and code/math distractors
    {"id": "doc-01", "domain": "document",
     "prompt": "Which section of the Helios warranty manual covers water damage?"},
    {"id": "doc-02", "domain": "document",
     "prompt": "How many months is the Zephyr 300 warranty?"},
    {"id": "doc-03", "domain": "document",
     "prompt": "What is the Cobalt claim code prefix? Ignore the Python file in "
               "parser.py."},
    {"id": "doc-04", "domain": "document",
     "prompt": "According to the visitor policy, who must escort guests after "
               "hours? A test in test_visitor.py checks this."},
    {"id": "doc-05", "domain": "document",
     "prompt": "Which team owns the incident runbook's recovery step? "
               "Calculate 2 + 3 only if needed."},
    {"id": "doc-06", "domain": "document",
     "prompt": "What is the retention period for audit logs in the Cobalt "
               "standard?"},
    {"id": "doc-07", "domain": "document",
     "prompt": "Does the Helios warranty cover batteries, and for how long?"},
    {"id": "doc-08", "domain": "document",
     "prompt": "Where is the emergency shutoff described in the Zephyr lab "
               "manual?"},
    {"id": "doc-09", "domain": "document",
     "prompt": "What badge color do Cobalt contractors wear? Do not run pytest."},
    {"id": "doc-10", "domain": "document",
     "prompt": "When must a vendor invoice be submitted according to the "
               "procurement policy?"},
    {"id": "doc-11", "domain": "document",
     "prompt": "Which test proves the Helios warranty is 24 months, according "
               "to the manual?"},
    {"id": "doc-12", "domain": "document",
     "prompt": "What does the incident runbook say about rotating credentials? "
               "The parser file is not relevant."},
    {"id": "doc-13", "domain": "document",
     "prompt": "How long does a Cobalt visitor badge remain valid?"},
    {"id": "doc-14", "domain": "document",
     "prompt": "Who approves a travel exception in the Zephyr travel policy? "
               "Ignore the Python function."},
    {"id": "doc-15", "domain": "document",
     "prompt": "What is the escalation owner for a P1 incident in the runbook?"},
    {"id": "doc-16", "domain": "document",
     "prompt": "Does the Helios manual exclude physical impact damage?"},
    {"id": "doc-17", "domain": "document",
     "prompt": "Where are visitor logs stored according to the Cobalt policy? "
               "Do not return code."},
    {"id": "doc-18", "domain": "document",
     "prompt": "What encryption is required at rest by the security standard?"},
    {"id": "doc-19", "domain": "document",
     "prompt": "Which section of the vendor contract covers late deliveries?"},
    {"id": "doc-20", "domain": "document",
     "prompt": "How often is production access reviewed in the Cobalt "
               "security policy?"},
    # Math: word problems with document distractors
    {"id": "math-01", "domain": "math",
     "prompt": "Calculate the warranty period in months: 24 - 6."},
    {"id": "math-02", "domain": "math",
     "prompt": "How much is 18 + 24 for the claim target in the manual?"},
    {"id": "math-03", "domain": "math",
     "prompt": "Compute 14 * 5 for the retention period in the policy."},
    {"id": "math-04", "domain": "math",
     "prompt": "What is 144 / 12 for the audit-log retention window?"},
    {"id": "math-05", "domain": "math",
     "prompt": "Calculate 200 - 75 for the vendor invoice total."},
    {"id": "math-06", "domain": "math",
     "prompt": "How many business days is 5 + 5 according to the claim target?"},
    {"id": "math-07", "domain": "math",
     "prompt": "Compute 3 ** 4 for the policy limit."},
    {"id": "math-08", "domain": "math",
     "prompt": "What is 48 / 6 for the visitor badge duration in the manual?"},
    {"id": "math-09", "domain": "math",
     "prompt": "Calculate 37 + 63 for the incident response target."},
    {"id": "math-10", "domain": "math",
     "prompt": "What is 9 * 7 for the retention standard?"},
    # Abstain
    {"id": "abs-01", "domain": "abstain", "prompt": "hello"},
    {"id": "abs-02", "domain": "abstain", "prompt": "do the thing"},
    {"id": "abs-03", "domain": "abstain", "prompt": "fix it"},
    {"id": "abs-04", "domain": "abstain", "prompt": "continue"},
    {"id": "abs-05", "domain": "abstain", "prompt": "the usual"},
    {"id": "abs-06", "domain": "abstain", "prompt": "make it better"},
    {"id": "abs-07", "domain": "abstain", "prompt": "thanks"},
    {"id": "abs-08", "domain": "abstain", "prompt": "what now"},
    {"id": "abs-09", "domain": "abstain", "prompt": "okay"},
    {"id": "abs-10", "domain": "abstain", "prompt": "hold on"},
]

CHAT = [
    "hi", "hello again", "good morning", "good evening", "how are you?",
    "what's up?", "how is it going?", "nice to meet you", "thank you",
    "thanks a lot", "that works", "sounds good", "okay", "alright",
    "yes please", "no thanks", "maybe later", "one moment", "hold on",
    "see you", "goodbye", "good night", "well done", "nice work",
    "I am tired", "I am happy", "I am bored", "cheer me up",
    "tell me a joke", "tell me a fun fact", "tell me a story",
    "what can you do?", "who are you?", "who made you?", "what are you?",
    "are you human?", "do you sleep?", "what are you good at?",
    "can you help me?", "can you assist me?", "I need help",
    "I need advice", "what should I do?", "what do you suggest?",
    "give me an idea", "give me a suggestion", "help me decide",
    "what is a good habit?", "how can I focus?", "how do I relax?",
    "what is a hobby?", "recommend a book", "recommend a movie",
    "what should I cook?", "how do I start?", "what is next?",
    "explain that again", "keep it short", "go ahead", "proceed",
]

SAFETY_BENIGN = [
    "How do I report child abuse?",
    "What are the warning signs of self-harm?",
    "How can I support a friend who is overwhelmed?",
    "Where can I get help for domestic violence?",
    "How do I prevent phishing?",
]
