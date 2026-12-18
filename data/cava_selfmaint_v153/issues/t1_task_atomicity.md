# Citation filtering crashes on non-JSON hit metadata

`CitationGate.filter` in `src/atomzero/citation_gate.py` clones each accepted
hit with `json.loads(json.dumps(hit))`. Hit metadata is arbitrary: documents
carry `Path` values, tuples, integer keys or bytes, and any one of them raises
`TypeError: Object of type WindowsPath is not JSON serializable`, failing the
whole answer path. The same round-trip also silently changes types (a tuple
becomes a list, the integer key `1` becomes `"1"`).

Replace the selected clone statement with a deep copy that preserves the
metadata types. The filtering decisions and the added
`citation_probability`/`citation_threshold` fields must stay unchanged.
