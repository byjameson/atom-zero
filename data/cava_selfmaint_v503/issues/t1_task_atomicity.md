# relations.extract_relations nonfinite limit OverflowError

The limit normalizer catches only (TypeError, ValueError) around int(limit); limit=float('inf') or Decimal('Infinity') raises OverflowError before docs is used, breaking the limit=100 fallback.

extract_relations(docs, limit=float('inf')) and limit=float('-inf') must not raise and must equal the default limit=100 result. Existing finite-limit clamping and invalid-string fallback stay unchanged.
