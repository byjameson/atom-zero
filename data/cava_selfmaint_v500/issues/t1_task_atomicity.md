# curiosity.propose_from_gaps nonfinite count OverflowError

gap_count() catches only (TypeError, ValueError) around int(gap.get('count', 1)); float('inf'), float('-inf') and Decimal('Infinity') raise OverflowError out of propose_from_gaps instead of using the fallback count of 1.

Nonfinite gap counts must be treated as count 1: visible with min_count=1 and excluded with min_count=2, with no OverflowError. Finite counts and existing TypeError/ValueError fallback unchanged.
