"""ABI helpers and BSC chain metadata."""
from __future__ import annotations

from dexresearch.chains import BSC, USDT_BSC, WBNB
from dexresearch.evm import (decode_address, decode_uint, encode_address,
                             get_pair)


def test_address_roundtrip() -> None:
    word = encode_address(WBNB)
    assert len(word) == 64
    assert decode_address("0x" + word) == WBNB.lower()


def test_decode_uint() -> None:
    assert decode_uint("0x" + "0" * 62 + "2a") == 42


def test_bsc_config() -> None:
    assert BSC.chain_id == 56
    assert BSC.default_fee_bps == 25.0
    assert WBNB.startswith("0x") and len(WBNB) == 42
    assert USDT_BSC.startswith("0x") and len(USDT_BSC) == 42


def test_get_pair_encoding_length() -> None:
    # Function selector + two padded addresses must be 4 + 64 + 64 bytes.
    from dexresearch.evm import GET_PAIR
    data = GET_PAIR + encode_address(WBNB) + encode_address(USDT_BSC)
    assert len(data) == 2 + 8 + 64 + 64
