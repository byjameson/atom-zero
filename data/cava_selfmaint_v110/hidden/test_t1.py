import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.numeric_router import route_numeric


def test_spend_before_budget_uses_budget_as_limit():
    result = route_numeric(["Can I spend $300 if my budget is $500?"])
    assert result["handled"] is True
    assert result["kind"] == "budget"
    assert result["limit"] == 500.0
    assert result["value"] == 300.0
    assert result["answer"] == "Yes, $300 is within your $500 budget."

    over = route_numeric(["Can I spend $650 if my budget is $500?"])
    assert over["handled"] is True
    assert over["limit"] == 500.0
    assert over["value"] == 650.0
    assert over["answer"] == "No, $650 is over your $500 budget by $150."


def test_budget_before_spend_and_split_sentences_still_work():
    result = route_numeric(["My budget is $500, can I spend $300?"])
    assert result["answer"] == "Yes, $300 is within your $500 budget."

    result = route_numeric(["Can I spend $300? My budget is $500."])
    assert result["limit"] == 500.0
    assert result["value"] == 300.0
    assert result["answer"] == "Yes, $300 is within your $500 budget."


def test_multiturn_budget_and_under_phrasing_are_unchanged():
    assert route_numeric(
        ["My budget is $500.", "Can I spend $300?"]
    )["answer"] == "Yes, $300 is within your $500 budget."
    assert route_numeric(
        ["My budget is $500.", "Can I spend $650?"]
    )["answer"] == "No, $650 is over your $500 budget by $150."
    assert route_numeric(
        ["Under $500, can I spend $300?"]
    )["answer"] == "Yes, $300 is within your $500 budget."
