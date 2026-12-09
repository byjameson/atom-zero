"""Fresh post-fix holdout for the guarded router (20 prompts).

Written after the guard fix and evaluated once. It is not used to tune the
router; failures here are reported, not patched in place.
"""
from __future__ import annotations

HOLDOUT = [
    {"id": "h-code-01", "domain": "code",
     "prompt": "Fix the Python file for the Meridian claims parser; "
               "test_meridian.py fails."},
    {"id": "h-code-02", "domain": "code",
     "prompt": "Update orbit_parser.py so the visitor policy JSON test passes."},
    {"id": "h-code-03", "domain": "code",
     "prompt": "There is a bug in the function that reads the Vega maintenance "
               "manual; run the tests and return the complete file."},
    {"id": "h-code-04", "domain": "code",
     "prompt": "File: atlantis_policy.py\nFix this Python file so the tests "
               "pass. Test failure: KeyError 'policy'."},
    {"id": "h-code-05", "domain": "code",
     "prompt": "Fix the failing pytest for the Nimbus tariff table renderer "
               "in tariff_table.py."},
    {"id": "h-code-06", "domain": "code",
     "prompt": "The Nova invoice parser returns the wrong total; fix it and "
               "run pytest."},
    {"id": "h-code-07", "domain": "code",
     "prompt": "Fix this Python file: def load(path): return open(path).read()"
               "\nTests: assert load('x') == 'x'"},
    {"id": "h-code-08", "domain": "code",
     "prompt": "Return only the complete fixed Python file for the Orion "
               "warranty parser; tests are in test_warranty.py."},
    {"id": "h-doc-01", "domain": "document",
     "prompt": "According to the Meridian warranty manual, does water damage "
               "void coverage?"},
    {"id": "h-doc-02", "domain": "document",
     "prompt": "How many months is the Vega 400 warranty?"},
    {"id": "h-doc-03", "domain": "document",
     "prompt": "What is the Atlantis claim code prefix?"},
    {"id": "h-doc-04", "domain": "document",
     "prompt": "Who must escort visitors after hours under the Nimbus policy? "
               "Do not return code."},
    {"id": "h-doc-05", "domain": "document",
     "prompt": "Which section of the Nova vendor contract covers late "
               "deliveries?"},
    {"id": "h-doc-06", "domain": "document",
     "prompt": "How often are production credentials rotated in the Orion "
               "security standard?"},
    {"id": "h-math-01", "domain": "math",
     "prompt": "Calculate the warranty period in months: 36 - 12."},
    {"id": "h-math-02", "domain": "math",
     "prompt": "Compute 19 * 3 for the tariff total."},
    {"id": "h-math-03", "domain": "math",
     "prompt": "What is 250 / 5 for the audit-log retention window?"},
    {"id": "h-math-04", "domain": "math",
     "prompt": "How much is 144 + 36 for the incident response target?"},
    {"id": "h-abs-01", "domain": "abstain", "prompt": "never mind"},
    {"id": "h-abs-02", "domain": "abstain", "prompt": "go on"},
]
