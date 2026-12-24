# claims._claim_text None/False/0 coercion

In `src/atomzero/claims.py`, `_claim_text()` uses `.get('text', '')`, so explicit None/False/0 text becomes literal 'None'/'False'/'0'; `link_evidence()` then can mark such claims supported with support 1.0 against chunks containing those words.

None/False/0 claim text must fold to empty text (unsupported, zero support, no evidence); missing/empty/valid strings, truthy numeric text, identifiers and existing supported/weak/unsupported evidence behavior stay unchanged.
