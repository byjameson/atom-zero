# NeuralReranker.embed crashes on an empty text list

`NeuralReranker.embed` in `src/atomzero/neural_embedder.py` collects one tensor
per batch and returns `torch.cat(rows, dim=0)`. With an empty input list the
loop never runs and `torch.cat` raises
`ValueError: torch.cat(): expected a non-empty list of Tensors`, so a caller
that embeds an optional or empty candidate set crashes instead of getting an
empty matrix.

Replace the selected `return torch.cat(rows, dim=0)` statement so an empty
input returns an empty tensor and a non-empty input keeps the existing
concatenated result.
