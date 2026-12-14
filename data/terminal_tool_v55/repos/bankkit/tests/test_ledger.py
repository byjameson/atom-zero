from bankkit.ledger import Ledger


def test_ledger_totals_entries_by_kind():
    ledger = Ledger()
    ledger.record("fee", 25)
    ledger.record("deposit", 500)
    ledger.record("fee", 75)
    assert ledger.total("fee") == 100
    assert ledger.total("deposit") == 500
    assert ledger.total("withdrawal") == 0
