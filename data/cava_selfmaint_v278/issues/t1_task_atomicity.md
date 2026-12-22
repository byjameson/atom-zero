# lora._adapter_int leaks OverflowError on infinite values

In `src/atomzero/lora.py`, `_adapter_int` catches (TypeError, ValueError) around int(value), so float('inf')/float('-inf') raise uncaught OverflowError out of geometry/load_adapter.

`_adapter_int` must reject non-finite numeric values with AdapterMergeError instead of leaking OverflowError, while preserving integral acceptance and existing bool/fraction/NaN/string rejection.
