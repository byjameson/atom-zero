# neural_embedder.NeuralReranker.__init__ non-finite/bool bounds

In `src/atomzero/neural_embedder.py`, Non-finite bounds raise OverflowError, bools are accepted as 1/0 and None leaks TypeError instead of ValueError.

Reject bool bounds and wrap both `int(...)` conversions in `try/except (TypeError, ValueError, OverflowError)` raising `ValueError("batch_size and max_length must be integers")`; preserve clamps and numeric-string conversion.
