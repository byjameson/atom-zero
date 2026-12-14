from textpipe.tokens import tokenize, unique_tokens


def test_tokenize_handles_mixed_case():
    assert tokenize("One TWO") == ["one", "two"]


def test_unique_tokens_preserves_first_seen_order():
    assert unique_tokens("b a b c a") == ["b", "a", "c"]
