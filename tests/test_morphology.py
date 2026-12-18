from atomzero.morphology import looks_turkish, skeleton, variants


def test_turkish_skeleton_handles_mutation_and_suffixes():
    assert skeleton("kitabı") == "kitap"
    assert skeleton("kitabın") == "kitap"
    assert skeleton("kitaplar") == "kitap"
    assert skeleton("ağacı") == "ağaç"
    assert skeleton("sokağı") == "sokak"
    assert skeleton("rengi") == "renk"
    assert skeleton("kanadı") == "kanat"
    assert skeleton("evler") == "ev"
    assert skeleton("sular") == "su"
    assert skeleton("yollar") == "yol"
    assert skeleton("şehir") == "şehr"
    assert skeleton("şehri") == "şehr"
    assert skeleton("burun") == "burn"
    assert skeleton("burnu") == "burn"
    assert skeleton("ağız") == "ağz"
    assert skeleton("ağzı") == "ağz"
    assert skeleton("isim") == "ism"
    assert skeleton("ismi") == "ism"
    assert skeleton("kayıt") == "kayd"
    assert skeleton("kaydı") == "kayd"
    # Common words that merely end in a suffix-like sequence must survive.
    assert skeleton("hasta") == "hasta"
    assert skeleton("masa") == "masa"


def test_turkish_detection_and_variants():
    assert looks_turkish("Kitap kapağı ne renk?")
    assert looks_turkish("Ev eski mi?")
    assert looks_turkish("Burun?")
    assert not looks_turkish("What is the capital of France?")
    assert not looks_turkish("her book")
    assert "kitab" in variants("kitap")
    assert "ağac" in variants("ağaç")
    assert "sokağ" in variants("sokak")
    assert "şehr" in variants("şehir")


def test_turkish_lower_folds_the_decomposed_dotted_i():
    import unicodedata

    from atomzero.morphology import turkish_lower

    decomposed = unicodedata.normalize("NFD", "\u0130LE")
    assert turkish_lower(decomposed) == "ile"


def test_closed_class_words_are_not_stripped():
    from atomzero.morphology import skeleton, variants

    assert skeleton("kendi") == "kendi"
    assert skeleton("kent") == "kent"
    assert set(variants("kendi")) & set(variants("kent")) == set()
    assert skeleton("hangi") == "hangi"


def test_long_rejected_suffix_does_not_fall_through():
    from atomzero.morphology import skeleton

    assert skeleton("s\u00fctl\u00fc") == "s\u00fctl\u00fc"
    assert skeleton("g\u00fc\u00e7l\u00fc") == "g\u00fc\u00e7l\u00fc"
    assert skeleton("kitab\u0131") == "kitap"
