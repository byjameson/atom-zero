def test_negative_constant_key_duplicate_is_reported():
    from atomzero.defect_scan import duplicate_dict_keys

    findings = duplicate_dict_keys("X = {-1: 'a', -1: 'b'}\n")
    assert len(findings) == 1
    assert findings[0]["kind"] == "duplicate_dict_key"
    assert findings[0]["key"] == -1


def test_none_key_duplicate_is_reported():
    from atomzero.defect_scan import duplicate_dict_keys

    findings = duplicate_dict_keys("X = {None: 1, None: 2}\n")
    assert len(findings) == 1
    assert findings[0]["kind"] == "duplicate_dict_key"
    assert findings[0]["key"] is None


def test_computed_and_unique_keys_stay_clean():
    from atomzero.defect_scan import duplicate_dict_keys

    source = 'key = "a"\nX = {key: 1, -1: 2, None: 3}\n'
    assert duplicate_dict_keys(source) == []
