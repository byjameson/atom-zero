# instruction_check.check_reply negative integer rejected

In `src/atomzero/instruction_check.py`, re.fullmatch(r'\d+', text) rejects '-4' with not_number_only, making negative number_only prompts impossible to pass even with the deterministic repair.

Allow an optional leading minus sign: `re.fullmatch(r"-?\d+", text)`.
