# claims.link_evidence stringifies non-string chunk to 'None'

In `src/atomzero/claims.py`, link_evidence scores a hit with chunk=None or other non-string value by stringifying it, so claim text containing 'none' can gain support from a missing chunk.

Validate that raw_chunk is a str before stripping/scoring; skip None, non-string and blank chunks while keeping valid string evidence scoring unchanged.
