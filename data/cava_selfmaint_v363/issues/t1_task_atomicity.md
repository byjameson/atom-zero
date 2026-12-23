# growth_report._load_json invalid UTF-8 replacement

In `src/atomzero/growth_report.py`, growth_report._load_json decodes invalid UTF-8 with replacement characters instead of raising ValueError, so CLI exits 1 without a proper input error.

Strictly decode UTF-8/UTF-8-SIG files and raise ValueError on malformed byte sequences; CLI input errors exit 2 with input error present; preserve valid JSON and missing-file behavior.
