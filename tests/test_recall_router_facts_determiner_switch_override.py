"""Hidden audit86 tests: recall_router._facts determiner switch override."""
from atomzero.recall_router import route_recall


def _language(messages):
    result = route_recall(messages)
    return result["value"]


def test_use_the_new_api_does_not_override_language():
    result = route_recall([
        "I use Python for this project.",
        "Actually, use the new API now.",
        "Which language are we using?",
    ])
    assert result["value"] == "Python"
    assert "Python" in result["answer"]


def test_switch_to_the_plan_does_not_override_language():
    assert _language([
        "I use Python for this project.",
        "Switch to the new plan.",
        "Which language are we using?",
    ]) == "Python"


def test_switch_to_a_plan_does_not_override_language():
    assert _language([
        "I use Python for this project.",
        "Switch to a new plan.",
        "Which language are we using?",
    ]) == "Python"


def test_use_an_editor_does_not_override_language():
    assert _language([
        "I use Python for this project.",
        "Actually, use an editor now.",
        "Which language are we using?",
    ]) == "Python"


def test_switch_to_this_setup_does_not_override_language():
    assert _language([
        "I use Python for this project.",
        "Switch to this new setup.",
        "Which language are we using?",
    ]) == "Python"


def test_change_to_that_option_does_not_override_language():
    assert _language([
        "I use Python for this project.",
        "Change it to that option.",
        "Which language are we using?",
    ]) == "Python"


def test_mixed_case_determiner_ignored_in_switch():
    assert _language([
        "I use Python for this project.",
        "Switch to The new plan.",
        "Which language are we using?",
    ]) == "Python"


def test_real_language_switch_still_overrides():
    assert _language([
        "I use Python for this project.",
        "Actually, use Rust now.",
        "Which language are we using?",
    ]) == "Rust"


def test_real_switch_to_language_still_overrides():
    assert _language([
        "I use Python for this project.",
        "Switch to Rust now.",
        "Which language are we using?",
    ]) == "Rust"


def test_real_switch_after_ignored_determiner_still_overrides():
    assert _language([
        "I use Python for this project.",
        "Actually, use the new API now.",
        "Actually, use Rust now.",
        "Which language are we using?",
    ]) == "Rust"


def test_written_in_language_phrasing_unchanged():
    assert _language([
        "We started in the morning.",
        "The project is written in Python.",
        "What language are we using?",
    ]) == "Python"


def test_facts_language_initial_detection_unchanged():
    from atomzero.recall_router import _facts

    facts = _facts([
        "I use Python for this project.",
        "Actually, use the new API now.",
    ])
    assert facts.get("language") == "Python"
