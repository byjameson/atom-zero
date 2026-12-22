# contradictions._number_value misparses leading-zero decimals as thousands grouping

In `src/atomzero/contradictions.py`, `_number_value('0.125')` returns Decimal('125') and `_number_value('0,125')` likewise; `_canonical_measure('0.500','','kg')` returns `mass:500000` instead of `mass:500`; compare_sources reports false numeric_mismatch between 0.125 and 0.1250 percent.

`_number_value`/`_canonical_number`/`_canonical_measure` must not treat a leading-zero decimal with exactly three fractional digits as thousands-grouped integer; preserve valid thousands/dot-grouping/decimal comma/unit/scale/negative/long-number behavior.
