from research.propose_edit import DEFAULT, parse_proposal


def test_parse_proposal_accepts_valid_json():
    result = parse_proposal(
        '{"lr": 5e-6, "steps": 150, "mix": "generated_only"}')
    assert result["valid"] is True
    assert result["choice"] == {"lr": 5e-6, "steps": 150,
                                "mix": "generated_only"}


def test_parse_proposal_rejects_out_of_menu_value():
    result = parse_proposal(
        '{"lr": 1.0, "steps": 150, "mix": "generated_only"}')
    assert result["valid"] is False
    assert result["choice"] == DEFAULT
    assert result["reason"] == "bad_lr"


def test_parse_proposal_rejects_missing_json():
    result = parse_proposal("I would use a small learning rate.")
    assert result["valid"] is False
    assert result["choice"] == DEFAULT
    assert result["reason"] == "no_json"


def test_parse_proposal_rejects_bad_json():
    result = parse_proposal('{"lr": 5e-6, "steps": }')
    assert result["valid"] is False
    assert result["reason"] == "bad_json"
