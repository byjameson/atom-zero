from buggy import deep_merge


def test_flat_override():
    assert deep_merge({"a": 1}, {"b": 2}) == {"a": 1, "b": 2}


def test_nested_merge():
    base = {"a": {"x": 1, "y": 2}}
    override = {"a": {"y": 3, "z": 4}}
    assert deep_merge(base, override) == {"a": {"x": 1, "y": 3, "z": 4}}


def test_deep_nesting():
    base = {"a": {"b": {"c": 1}}}
    override = {"a": {"b": {"d": 2}}}
    assert deep_merge(base, override) == {"a": {"b": {"c": 1, "d": 2}}}


def test_inputs_are_not_mutated():
    base = {"a": {"x": 1}}
    override = {"a": {"y": 2}}
    deep_merge(base, override)
    assert base == {"a": {"x": 1}}
    assert override == {"a": {"y": 2}}


def test_type_replacement():
    assert deep_merge({"a": {"x": 1}}, {"a": 5}) == {"a": 5}


def test_override_only_nested():
    assert deep_merge({}, {"a": {"x": 1}}) == {"a": {"x": 1}}
