"""Triangular cycle math tests."""
from __future__ import annotations

import pytest

from dexresearch.costs import GasModel
from dexresearch.triangular import PoolBook, scan_cycle
from dexresearch.v2 import V2Pool


def book() -> PoolBook:
    return PoolBook([
        V2Pool("WBNB", "USDT", 1_000_000, 2_000_000, fee_bps=0),
        V2Pool("USDT", "BUSD", 2_000_000, 2_000_000, fee_bps=0),
        V2Pool("BUSD", "WBNB", 1_200_000, 1_000_000, fee_bps=0),
    ])


def test_cycle_can_be_profitable_before_gas() -> None:
    result = scan_cycle(book(), ["WBNB", "USDT", "BUSD", "WBNB"],
                        max_input=1000, steps=100,
                        gas=GasModel(gas_units=0), token_in_usd=1.0)
    assert result is not None
    assert result.profitable
    assert len(result.legs) == 3


def test_gas_kills_cycle() -> None:
    result = scan_cycle(book(), ["WBNB", "USDT", "BUSD", "WBNB"],
                        max_input=1000, steps=100,
                        gas=GasModel(gas_units=1_000_000_000,
                                     base_fee_gwei=1000, native_usd=3000),
                        token_in_usd=1.0)
    assert result is not None
    assert not result.profitable


def test_invalid_path() -> None:
    with pytest.raises(ValueError):
        scan_cycle(book(), ["WBNB", "USDT"], 1000)
