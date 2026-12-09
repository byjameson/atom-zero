"""A third disjoint authored task family: JSON/dict transformations.

20 tasks, split into train1 (6), train2 (6) and holdout (8). Every task has a
deterministic pytest check. The family is independent of HumanEval, MBPP and
the 24-task authored code holdout.
"""
from __future__ import annotations


def _task(name: str, split: str, starter: str, solution: str,
          tests: str) -> dict:
    return {
        "name": name,
        "kind": "implement",
        "split": split,
        "starter": starter,
        "solution": solution,
        "tests": tests,
        "failure": "NotImplementedError",
    }


TASKS = [
    # train1
    _task(
        "json_get_key", "train1",
        '''def get_key(data, key, default=None):
    """Return data[key], or default when the key is missing."""
    raise NotImplementedError
''',
        '''def get_key(data, key, default=None):
    return data.get(key, default)
''',
        '''def test_get_key():
    assert get_key({"a": 1}, "a") == 1
    assert get_key({"a": 1}, "b", 0) == 0
    assert get_key({}, "x") is None
''',
    ),
    _task(
        "json_set_key", "train1",
        '''def set_key(data, key, value):
    """Return a shallow copy of data with key set to value."""
    raise NotImplementedError
''',
        '''def set_key(data, key, value):
    out = dict(data)
    out[key] = value
    return out
''',
        '''def test_set_key():
    original = {"a": 1}
    out = set_key(original, "b", 2)
    assert out == {"a": 1, "b": 2}
    assert original == {"a": 1}
''',
    ),
    _task(
        "json_merge", "train1",
        '''def merge_dicts(a, b):
    """Merge two dicts; keys in b win. Return a new dict."""
    raise NotImplementedError
''',
        '''def merge_dicts(a, b):
    out = dict(a)
    out.update(b)
    return out
''',
        '''def test_merge_dicts():
    assert merge_dicts({"a": 1, "b": 2}, {"b": 3, "c": 4}) == {
        "a": 1, "b": 3, "c": 4}
''',
    ),
    _task(
        "json_invert", "train1",
        '''def invert_dict(data):
    """Swap keys and values. Values are unique."""
    raise NotImplementedError
''',
        '''def invert_dict(data):
    return {value: key for key, value in data.items()}
''',
        '''def test_invert_dict():
    assert invert_dict({"a": 1, "b": 2}) == {1: "a", 2: "b"}
''',
    ),
    _task(
        "json_pick", "train1",
        '''def pick_keys(data, keys):
    """Return a new dict containing only the requested keys that exist."""
    raise NotImplementedError
''',
        '''def pick_keys(data, keys):
    return {key: data[key] for key in keys if key in data}
''',
        '''def test_pick_keys():
    assert pick_keys({"a": 1, "b": 2, "c": 3}, ["a", "c", "z"]) == {
        "a": 1, "c": 3}
''',
    ),
    _task(
        "json_count", "train1",
        '''def count_items(items):
    """Count occurrences of each item and return a dict."""
    raise NotImplementedError
''',
        '''def count_items(items):
    out = {}
    for item in items:
        out[item] = out.get(item, 0) + 1
    return out
''',
        '''def test_count_items():
    assert count_items(["a", "b", "a"]) == {"a": 2, "b": 1}
''',
    ),
    # train2
    _task(
        "json_group_by", "train2",
        '''def group_by(items, key):
    """Group dicts by their key value, preserving order."""
    raise NotImplementedError
''',
        '''def group_by(items, key):
    out = {}
    for item in items:
        out.setdefault(item[key], []).append(item)
    return out
''',
        '''def test_group_by():
    rows = [{"k": "a", "v": 1}, {"k": "b", "v": 2}, {"k": "a", "v": 3}]
    assert group_by(rows, "k") == {
        "a": [{"k": "a", "v": 1}, {"k": "a", "v": 3}],
        "b": [{"k": "b", "v": 2}],
    }
''',
    ),
    _task(
        "json_pluck", "train2",
        '''def pluck(items, key):
    """Return the list of values for key from a list of dicts."""
    raise NotImplementedError
''',
        '''def pluck(items, key):
    return [item[key] for item in items]
''',
        '''def test_pluck():
    assert pluck([{"x": 1}, {"x": 2}], "x") == [1, 2]
''',
    ),
    _task(
        "json_sort_by_key", "train2",
        '''def sort_by_key(items, key):
    """Return a new list sorted by item[key]."""
    raise NotImplementedError
''',
        '''def sort_by_key(items, key):
    return sorted(items, key=lambda item: item[key])
''',
        '''def test_sort_by_key():
    assert sort_by_key([{"x": 3}, {"x": 1}], "x") == [{"x": 1}, {"x": 3}]
''',
    ),
    _task(
        "json_flatten", "train2",
        '''def flatten_dict(data, prefix=""):
    """Flatten nested dicts into dotted keys."""
    raise NotImplementedError
''',
        '''def flatten_dict(data, prefix=""):
    out = {}
    for key, value in data.items():
        name = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            out.update(flatten_dict(value, name))
        else:
            out[name] = value
    return out
''',
        '''def test_flatten_dict():
    assert flatten_dict({"a": {"b": 1}, "c": 2}) == {"a.b": 1, "c": 2}
''',
    ),
    _task(
        "json_unflatten", "train2",
        '''def unflatten_dict(data):
    """Turn dotted keys back into nested dicts."""
    raise NotImplementedError
''',
        '''def unflatten_dict(data):
    out = {}
    for key, value in data.items():
        parts = key.split(".")
        current = out
        for part in parts[:-1]:
            current = current.setdefault(part, {})
        current[parts[-1]] = value
    return out
''',
        '''def test_unflatten_dict():
    assert unflatten_dict({"a.b": 1, "c": 2}) == {"a": {"b": 1}, "c": 2}
''',
    ),
    _task(
        "json_deep_get", "train2",
        '''def deep_get(data, path):
    """Read a dotted path, returning None when any part is missing."""
    raise NotImplementedError
''',
        '''def deep_get(data, path):
    current = data
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current
''',
        '''def test_deep_get():
    data = {"a": {"b": {"c": 5}}}
    assert deep_get(data, "a.b.c") == 5
    assert deep_get(data, "a.x") is None
''',
    ),
    # holdout
    _task(
        "json_deep_set", "holdout",
        '''def deep_set(data, path, value):
    """Return a deep copy with the dotted path set to value."""
    raise NotImplementedError
''',
        '''import copy


def deep_set(data, path, value):
    out = copy.deepcopy(data)
    current = out
    parts = path.split(".")
    for part in parts[:-1]:
        current = current.setdefault(part, {})
    current[parts[-1]] = value
    return out
''',
        '''def test_deep_set():
    original = {"a": {"b": 1}}
    out = deep_set(original, "a.c", 2)
    assert out == {"a": {"b": 1, "c": 2}}
    assert original == {"a": {"b": 1}}
''',
    ),
    _task(
        "json_to_json", "holdout",
        '''def to_json(obj):
    """Return a sorted JSON string with default separators."""
    raise NotImplementedError
''',
        '''import json


def to_json(obj):
    return json.dumps(obj, sort_keys=True)
''',
        '''def test_to_json():
    assert to_json({"b": 2, "a": 1}) == '{"a": 1, "b": 2}'
''',
    ),
    _task(
        "json_from_json", "holdout",
        '''def from_json(text):
    """Parse a JSON string."""
    raise NotImplementedError
''',
        '''import json


def from_json(text):
    return json.loads(text)
''',
        '''def test_from_json():
    assert from_json('{"a": 1}') == {"a": 1}
''',
    ),
    _task(
        "json_sum_by_key", "holdout",
        '''def sum_by_key(items, group_key, value_key):
    """Sum value_key grouped by group_key."""
    raise NotImplementedError
''',
        '''def sum_by_key(items, group_key, value_key):
    out = {}
    for item in items:
        out[item[group_key]] = out.get(item[group_key], 0) + item[value_key]
    return out
''',
        '''def test_sum_by_key():
    rows = [{"k": "a", "v": 2}, {"k": "a", "v": 3}, {"k": "b", "v": 1}]
    assert sum_by_key(rows, "k", "v") == {"a": 5, "b": 1}
''',
    ),
    _task(
        "json_unique_by", "holdout",
        '''def unique_by(items, key):
    """Keep the first item for each key value, preserving order."""
    raise NotImplementedError
''',
        '''def unique_by(items, key):
    seen = set()
    out = []
    for item in items:
        value = item[key]
        if value not in seen:
            seen.add(value)
            out.append(item)
    return out
''',
        '''def test_unique_by():
    rows = [{"id": 1, "v": "a"}, {"id": 1, "v": "b"}, {"id": 2, "v": "c"}]
    assert unique_by(rows, "id") == [
        {"id": 1, "v": "a"}, {"id": 2, "v": "c"}]
''',
    ),
    _task(
        "json_chunk_dict", "holdout",
        '''def chunk_dict(data, size):
    """Split a dict into a list of dicts of at most size items."""
    raise NotImplementedError
''',
        '''def chunk_dict(data, size):
    items = list(data.items())
    return [dict(items[i:i + size]) for i in range(0, len(items), size)]
''',
        '''def test_chunk_dict():
    assert chunk_dict({"a": 1, "b": 2, "c": 3}, 2) == [
        {"a": 1, "b": 2}, {"c": 3}]
''',
    ),
    _task(
        "json_rename_keys", "holdout",
        '''def rename_keys(data, mapping):
    """Rename keys using mapping; missing mappings keep the old key."""
    raise NotImplementedError
''',
        '''def rename_keys(data, mapping):
    return {mapping.get(key, key): value for key, value in data.items()}
''',
        '''def test_rename_keys():
    assert rename_keys({"a": 1, "b": 2}, {"a": "x"}) == {"x": 1, "b": 2}
''',
    ),
    _task(
        "json_drop_none", "holdout",
        '''def drop_none(data):
    """Remove top-level keys whose value is None."""
    raise NotImplementedError
''',
        '''def drop_none(data):
    return {key: value for key, value in data.items() if value is not None}
''',
        '''def test_drop_none():
    assert drop_none({"a": 1, "b": None, "c": {"d": None}}) == {
        "a": 1, "c": {"d": None}}
''',
    ),
]
