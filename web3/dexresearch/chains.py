"""Chain metadata for DEX research (read-only)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EvmChain:
    name: str
    chain_id: int
    rpc_url: str
    native_symbol: str
    native_usd: float
    factory: str
    router: str
    default_fee_bps: float
    gas_units: float = 150_000.0
    base_fee_gwei: float = 1.0


BSC = EvmChain(
    name="bsc",
    chain_id=56,
    rpc_url="https://bsc-dataseed.binance.org",
    native_symbol="BNB",
    native_usd=600.0,
    factory="0xca143ce32fe78f1f7019d7d551a6402fc5350c73",
    router="0x10ed43c718714eb63d5aa57b78b54704e256024e",
    default_fee_bps=25.0,
    gas_units=150_000.0,
    base_fee_gwei=1.0,
)

BISWAP_FACTORY = "0x858e3312ed3a876947ea49d572a7c42de08af7ee"
BISWAP_ROUTER = "0x3a6d8ca21d1cf76f653a67577fa0d27453350dd8"
MDEX_FACTORY = "0x3cd1c46068daea5ebb0d3f55f6915b10648062b8"
APESWAP_FACTORY = "0x0841bd0b734e4f5853f0dd8d7ea041c241fb0da6"
BAKERYSWAP_FACTORY = "0x01bf7c66c6bd861915cdaae475042d3c4bae16a7"

# BSC token addresses, lowercase for JSON-RPC.
WBNB = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"
USDT_BSC = "0x55d398326f99059ff775485246999027b3197955"
BUSD_BSC = "0xe9e7cea3dedca5984780bafc599bd69add087d56"

# Solana is intentionally metadata-only until a separate account/AMM adapter
# exists; its transaction model is not EVM.
SOLANA = {
    "name": "solana",
    "rpc_url": "https://api.mainnet-beta.solana.com",
    "native_symbol": "SOL",
    "base_fee_lamports": 5000,
    "note": "requires solana-py/Jupiter/Raydium adapter; not implemented",
}
