# consensus._compatible compares raw numeric strings

In `src/atomzero/consensus.py`, `_compatible()` compares raw `_numbers()` substrings as strings. Equal values `"10"` vs `"10.0"`, `"1,000"` vs `"1000"`, `"1,5"` vs `"1.5"`, `"0.5"` vs `"0.50"` are treated as incompatible, splitting the same claim into two clusters (`cluster_count=2`, `consensus_clusters=0`, `conflict_count=0`).

Normalize each raw number with `contradictions._number_value` (Decimal or None) before set comparison.
