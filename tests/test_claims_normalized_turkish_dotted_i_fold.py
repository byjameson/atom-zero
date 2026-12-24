"""Hidden audit77 tests: claims._normalized Turkish dotted I fold.

Target: atomzero/claims.py::_normalized(). str(text).lower() turns Turkish
capital dotted I (U+0130) into "i" plus combining dot above (U+0307), so
"\u0130zmir" and "izmir" normalize differently and receive different claim IDs
(_claim_id hashes _normalized(text)), unlike the already-folded comparison
features. Dotted-I text must fold to ASCII "i" consistently; whitespace,
None/empty handling, other diacritics, punctuation and ASCII IDs stay
unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import hashlib

from atomzero.claims import _claim_id, _normalized, extract_claims


# ---------------------------------------------------------------- defects

def test_defect_normalized_turkish_dotted_i_folds_to_i():
    assert _normalized("\u0130zmir") == "izmir"
    assert _normalized("\u0130ZM\u0130R") == "izmir"


def test_defect_normalized_uppercase_and_whitespace():
    assert _normalized("  \u0130STANBUL\t office ") == "istanbul office"
    assert _normalized("A \u0130 B") == "a i b"


def test_defect_claim_id_dotted_i_matches_ascii():
    assert _claim_id("\u0130zmir has a port.", 0) == _claim_id(
        "izmir has a port.", 0)
    assert _claim_id("\u0130STANBUL office 5", 1) == _claim_id(
        "istanbul office 5", 1)


def test_defect_extract_claims_id_dotted_i_matches_ascii():
    dotted = extract_claims("\u0130zmir has a port.")
    ascii_claims = extract_claims("izmir has a port.")
    assert len(dotted) == 1
    assert len(ascii_claims) == 1
    assert dotted[0]["claim_id"] == ascii_claims[0]["claim_id"]


def test_defect_combining_dot_stripped():
    assert _normalized("i\u0307stanbul 5") == "istanbul 5"
    assert _normalized("\u0130stanbul 5") == "istanbul 5"


# ---------------------------------------------------------------- controls

def test_control_ascii_and_whitespace_normalization_unchanged():
    assert _normalized(None) == ""
    assert _normalized("   ") == ""
    assert _normalized("Hello   WORLD") == "hello world"
    assert _normalized(" Hello\tWORLD\n") == "hello world"


def test_control_other_diacritics_and_dotless_i_unchanged():
    assert _normalized("ÇĞÖŞÜ") == "çğöşü"
    assert _normalized("ılık") == "ılık"
    assert _normalized("Straße") == "straße"
    assert _normalized("Istanbul") == "istanbul"


def test_control_ascii_claim_id_stable_digest():
    digest = hashlib.sha1(b"izmir has a port.").hexdigest()[:8]
    assert _claim_id("izmir has a port.", 0) == f"c001-{digest}"
    assert _claim_id(" The battery lasts 8 hours. ", 2).startswith("c003-")


def test_control_distinct_claims_keep_distinct_ids():
    claims = extract_claims(
        "The battery lasts 8 hours. The battery weighs 2 kg.")
    ids = [claim["claim_id"] for claim in claims]
    assert len(claims) == 2
    assert len(set(ids)) == 2
    assert [prefix[:4] for prefix in ids] == ["c001", "c002"]


def test_control_punctuation_and_digits_preserved():
    assert _normalized("Hello, WORLD! 42") == "hello, world! 42"
    assert _normalized("R-42 ships 2026-05-04.") == "r-42 ships 2026-05-04."
