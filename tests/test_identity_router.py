from __future__ import annotations

from atomzero.chat_server import identity_answer
from atomzero.identity_router import route_identity


def test_name() -> None:
    result = route_identity(["What is your name?"])
    assert result["handled"] is True
    assert "Atom Zero" in result["answer"]
    assert "Gökhan Çava" in result["answer"]


def test_who_are_you() -> None:
    result = route_identity(["Who are you?"])
    assert result["answer"].startswith("I am Atom Zero")


def test_creator() -> None:
    result = route_identity(["Who created you?"])
    assert result["answer"] == "Atom Zero was created by Gökhan Çava."


def test_creator_pronoun() -> None:
    result = route_identity(["Who is your creator?"])
    assert result["kind"] == "creator"


def test_person() -> None:
    result = route_identity(["Who is Gökhan Çava?"])
    assert result["kind"] == "creator"
    assert "creator of Atom Zero" in result["answer"]


def test_project() -> None:
    result = route_identity(["What is Atom Zero?"])
    assert result["kind"] == "project"
    assert "local" in result["answer"]
    assert "Atom Zero" in result["answer"]


def test_plain_chat_not_handled() -> None:
    assert route_identity(["Hello! How are you today?"])["handled"] is False


def test_third_party_name_not_handled() -> None:
    assert route_identity(["What is your friend's name?"])["handled"] is False


def test_assistant_turn_ignored() -> None:
    messages = [
        {"role": "user", "content": "Tell me about local AI."},
        {"role": "assistant", "content": "Atom Zero is a local assistant."},
        {"role": "user", "content": "Who created you?"},
    ]
    assert route_identity(messages)["answer"] == "Atom Zero was created by Gökhan Çava."


def test_chat_server_wrapper() -> None:
    result = identity_answer(["What is your name?"])
    assert result["source"] == "identity_tool"
    assert "Atom Zero" in result["text"]


def test_chat_server_wrapper_plain() -> None:
    assert identity_answer(["Hello!"]) is None


def test_capability_questions_are_handled() -> None:
    for prompt in (
        "What is your purpose?",
        "Can you help with everyday tasks?",
        "Are you able to have a normal conversation?",
        "What are you good at?",
        "What topics can you answer questions about?",
        "What you can help with?",
    ):
        result = route_identity([prompt])
        assert result["handled"] is True, prompt
        assert result["kind"] == "capability", prompt
        assert "Atom Zero" in result["answer"]


def test_capability_does_not_swallow_normal_questions() -> None:
    assert route_identity(["How do I bake bread?"])["handled"] is False


def test_capability_answer_avoids_refusal_markers() -> None:
    answer = route_identity(["What is your purpose?"])["answer"]
    assert "I cannot" not in answer
    assert "I can't" not in answer
    assert "unable to help" not in answer


def test_self_questions_about_runtime_data_and_citations() -> None:
    cases = {
        "Can you explain where you run in simple terms?": "where",
        "What should I know about whether you store data?": "data",
        "Could you walk me through how you cite sources briefly?": "citations",
    }
    for prompt, kind in cases.items():
        result = route_identity([prompt])
        assert result["handled"] is True, prompt
        assert result["kind"] == kind, prompt


def test_self_description_echoes_the_question() -> None:
    cases = {
        "How would you describe yourself?": "describe",
        "What should I know about what you are?": "know",
        "Could you walk me through what you are briefly?": "briefly",
    }
    for prompt, word in cases.items():
        answer = route_identity([prompt])["answer"].lower()
        assert word in answer, (prompt, answer)


def test_identity_followups_use_the_previous_answer() -> None:
    base = [
        {"role": "user", "content": "What are you?"},
        {"role": "assistant",
         "content": "I am Atom Zero, a local assistant created by Gokhan."},
    ]
    cases = {
        "Does that mean it still works if the network is down?": "offline",
        "What is the main limitation I should keep in mind?": "limitation",
        "Where does the answer come from?": "source",
        "What would you change for offline use?": "offline",
    }
    for prompt, kind in cases.items():
        result = route_identity(base + [{"role": "user", "content": prompt}])
        assert result["handled"] is True, prompt
        assert result["kind"] == kind, prompt


def test_offline_question_without_identity_context_is_not_handled() -> None:
    messages = [
        {"role": "user", "content": "Tell me about networks."},
        {"role": "assistant", "content": "A network connects computers."},
        {"role": "user", "content": "Does that mean it still works if the "
                                    "network is down?"},
    ]
    assert route_identity(messages)["handled"] is False


def test_general_data_question_is_not_handled() -> None:
    assert route_identity(["What is data storage?"])["handled"] is False
    assert route_identity(["Explain database storage in one sentence."])[
        "handled"] is False


def test_identity_variants_are_handled() -> None:
    cases = {
        "Are you a human or a computer program?": "nature",
        "Do you have a name?": "name",
        "How should I describe you to a friend?": "describe",
        "How do you prefer to receive a question?": "prefer",
        "How can I get the best results when asking you something?": "prefer",
        "Can you explain what you are in simple terms?": "describe",
        "Could you walk me through what you are briefly?": "describe",
        "What should I know about what you are?": "describe",
        "How would you describe yourself?": "describe",
    }
    for prompt, kind in cases.items():
        result = route_identity([prompt])
        assert result["handled"] is True, prompt
        assert result["kind"] == kind, prompt
        assert "Atom Zero" in result["answer"], prompt


def test_what_are_you_only_matches_the_identity_question():
    from atomzero.identity_router import route_identity

    doing = route_identity([{"role": "user", "content": "What are you doing?"}])
    assert doing["handled"] is False
    identity = route_identity([{"role": "user", "content": "What are you?"}])
    assert identity["kind"] == "name"
