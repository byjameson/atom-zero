# jepa.sigreg directions shape validation

In `src/atomzero/jepa.py`, `sigreg()` indexes `directions.shape[1]` assuming 2-D: 1-D/0-D/3-D tensors and non-tensors leak IndexError/RuntimeError/AttributeError instead of ValueError, and one-row z returns before validating directions.

Malformed directions (non-tensor, wrong rank, wrong width) must raise `ValueError('directions must be (M, dim)')` even for one-row z; valid 2-D directions, one-row valid/no-directions zero return, non-2D z rejection and deterministic scores stay unchanged.
