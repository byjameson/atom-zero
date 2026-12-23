# copy_tool._normalize_pairs stringifies None key/value to 'None'

In `src/atomzero/copy_tool.py`, copy_tool._normalize_pairs converts None keys/values with str(), so render_pairs([('a', None)]) returns {'a':'None'} and [(None,'x')] returns {'None':'x'} instead of raising ValueError for missing key/value.

_normalize_pairs must check None key/value before string conversion and raise ValueError naming missing key/value, preserving literal string 'None', non-None scalars, duplicate/empty-pair errors and round-trip rendering in json/kv/yaml.
