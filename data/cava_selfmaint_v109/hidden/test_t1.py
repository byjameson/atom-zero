import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.morphology import strip_query_stopwords


def test_uppercase_turkish_stopwords_are_dropped():
    words = ["İÇİN", "GİBİ", "DEĞİL", "ÇOK", "ÖNCE", "ŞEY", "VE",
             "KİTAP", "Ankara"]
    assert strip_query_stopwords(words) == ["KİTAP", "Ankara"]


def test_mixed_case_turkish_stopwords_are_dropped():
    assert strip_query_stopwords(["İle", "İSE", "BİR", "Kitap"]) == ["Kitap"]


def test_lowercase_stopwords_and_content_words_are_unchanged():
    assert strip_query_stopwords(
        ["için", "gibi", "değil", "kitap", "Ankara"]) == ["kitap", "Ankara"]
    assert strip_query_stopwords(["için", "kitap"]) == ["kitap"]
