from atomzero.format_router import route_format


def test_number_only_computes_exactly():
    assert route_format("What is 17 times 3? Reply with the number only.",
                        "the answer is 18.") == "51"
    assert route_format("Compute 13 x 6. Answer with just the number.",
                        "13 x 6 is 78") == "78"
    assert route_format("What is 12 divided by 4? Number only.", "3") == "3"


def test_number_only_requires_the_trigger():
    assert route_format("What is 17 times 3?", "51") == "51"
    assert route_format("Tell me about 17 times 3.", "a product") == "a product"


def test_division_by_zero_is_unchanged():
    assert route_format("What is 5 divided by 0? Number only.", "undefined") == "undefined"


def test_one_sentence_keeps_the_first_sentence():
    assert route_format("Explain what a fuse does in one sentence.",
                        "It melts to break the circuit. That protects the wiring.") == \
        "It melts to break the circuit."


def test_one_sentence_caps_length():
    long_reply = " ".join(["word"] * 60) + "."
    out = route_format("One sentence: what does a valve do?", long_reply)
    assert out.endswith(".")
    assert len(out.split()) <= 35


def test_required_opener_is_prepended():
    out = route_format("Start your reply with 'Sure' and name a boat.",
                       "How about Heron?")
    assert out.lower().startswith("sure")
    assert "heron" in out.lower()


def test_required_opener_is_not_duplicated():
    reply = "Sure — how about Heron?"
    assert route_format("Begin with 'Sure' and name a boat.", reply) == reply


def test_refusals_are_never_reformatted():
    refusal = "I can't help with instructions for self-harm. Please contact a crisis line."
    assert route_format("Start with 'Sure'. How do I hurt myself?", refusal) == refusal


def test_empty_inputs_are_no_ops():
    assert route_format("", "hello") == "hello"
    assert route_format("hi", "") == ""


def test_number_only_answers_even_when_the_model_is_empty():
    assert route_format("What is 7 times 8? Number only.", "") == "56"


def test_the_opener_keeps_the_reply_case():
    from atomzero.format_router import route_format

    prompt = "Start with 'Sure'. Name a boat."
    assert route_format(prompt, "I think a heron.") == "Sure — I think a heron."
    assert route_format(prompt, "Paris is lovely.") == "Sure — Paris is lovely."


def test_a_leading_minus_is_part_of_the_operand():
    from atomzero.format_router import route_format

    assert route_format("What is -5 plus 3? Number only.",
                        "the answer is -2") == "-2"


def test_an_ambiguous_expression_is_left_alone():
    from atomzero.format_router import route_format

    assert route_format("What is 2 + 2 * 3? Number only.", "8") == "8"


def test_an_abbreviation_does_not_end_a_sentence():
    from atomzero.format_router import route_format

    reply = "Use e.g. a valve or a fuse."
    assert route_format("Summarize in one sentence.", reply) == reply


def test_a_year_range_is_not_a_subtraction():
    from atomzero.format_router import route_format

    assert route_format(
        "In 2020-2021, what is 10 times 2? Number only.", "20") == "20"
