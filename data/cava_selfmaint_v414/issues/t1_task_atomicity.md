# claims._comparison_features Turkish dotted-I entity fold

In `src/atomzero/claims.py`, `_comparison_features()` normalizes entities with `entity.lower()`. Turkish capital dotted I (U+0130) lowercases to `i` plus a combining dot above (U+0307), so `\u0130stanbul` and `Istanbul` are different entities and `compare_claims` misses their numeric conflict.

Turkish dotted-I entities must fold to the same ASCII `i` form as `Istanbul`/`i` and be detected as shared entities in `compare_claims`; ASCII/other entities, lowercase sorting and existing conflict rules stay unchanged.
