"""Read-only DEX research CLI. No wallet, no signing, no live orders."""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict

from .arbitrage import scan_v2_arbitrage
from .chains import BSC, BUSD_BSC, USDT_BSC, WBNB
from .costs import GasModel
from .evm import fetch_v2_pool
from .v2 import V2Pool, quote_v2
from .v3 import V3Pool, quote_v3


def cmd_quote_v2(args) -> int:
    pool = V2Pool(args.token0, args.token1, args.reserve0, args.reserve1,
                  fee_bps=args.fee_bps)
    quote = quote_v2(pool, args.token_in, args.amount_in)
    print(json.dumps(asdict(quote), indent=2))
    return 0


def cmd_quote_v3(args) -> int:
    pool = V3Pool(args.token0, args.token1, args.liquidity,
                  args.sqrt_price, fee_bps=args.fee_bps)
    quote = quote_v3(pool, args.token_in, args.amount_in)
    print(json.dumps(asdict(quote), indent=2))
    return 0


def cmd_fetch_pool(args) -> int:
    chain = BSC
    pool, pair = fetch_v2_pool(
        args.rpc or chain.rpc_url, chain.factory, args.token0, args.token1,
        args.symbol0, args.symbol1, args.fee_bps)
    result = {
        "chain": chain.name,
        "pair": pair,
        "token0": args.symbol0,
        "token1": args.symbol1,
        "reserve0": pool.reserve0,
        "reserve1": pool.reserve1,
        "fee_bps": pool.fee_bps,
    }
    if args.quote_in:
        quote = quote_v2(pool, args.quote_in, args.amount_in)
        result["quote"] = asdict(quote)
    print(json.dumps(result, indent=2))
    return 0


def cmd_arb_v2(args) -> int:
    a = V2Pool(args.token0, args.token1, args.a0, args.a1,
               fee_bps=args.fee_a_bps)
    b = V2Pool(args.token0, args.token1, args.b0, args.b1,
               fee_bps=args.fee_b_bps)
    gas = GasModel(gas_units=args.gas_units,
                   base_fee_gwei=args.base_fee_gwei,
                   priority_fee_gwei=args.priority_fee_gwei,
                   native_usd=args.native_usd)
    best = scan_v2_arbitrage(a, b, args.token_in, args.max_input,
                             steps=args.steps, gas=gas,
                             token_in_usd=args.token_in_usd)
    print(json.dumps(asdict(best) if best else None, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    q2 = sub.add_parser("quote-v2", help="Uniswap-v2 exact-input quote")
    q2.add_argument("--token0", required=True)
    q2.add_argument("--token1", required=True)
    q2.add_argument("--reserve0", type=float, required=True)
    q2.add_argument("--reserve1", type=float, required=True)
    q2.add_argument("--fee-bps", type=float, default=30.0)
    q2.add_argument("--token-in", required=True)
    q2.add_argument("--amount-in", type=float, required=True)
    q2.set_defaults(func=cmd_quote_v2)

    q3 = sub.add_parser("quote-v3", help="single-range Uniswap-v3 quote")
    q3.add_argument("--token0", required=True)
    q3.add_argument("--token1", required=True)
    q3.add_argument("--liquidity", type=float, required=True)
    q3.add_argument("--sqrt-price", type=float, required=True)
    q3.add_argument("--fee-bps", type=float, default=500.0)
    q3.add_argument("--token-in", required=True)
    q3.add_argument("--amount-in", type=float, required=True)
    q3.set_defaults(func=cmd_quote_v3)

    fetch = sub.add_parser("fetch-pool", help="read a BSC v2 pool via RPC")
    fetch.add_argument("--token0", default=WBNB)
    fetch.add_argument("--token1", default=USDT_BSC)
    fetch.add_argument("--symbol0", default="WBNB")
    fetch.add_argument("--symbol1", default="USDT")
    fetch.add_argument("--fee-bps", type=float, default=25.0)
    fetch.add_argument("--rpc", default="")
    fetch.add_argument("--quote-in", default="")
    fetch.add_argument("--amount-in", type=float, default=0.0)
    fetch.set_defaults(func=cmd_fetch_pool)

    arb = sub.add_parser("arb-v2", help="scan cross-DEX v2 arbitrage")
    arb.add_argument("--token0", required=True)
    arb.add_argument("--token1", required=True)
    arb.add_argument("--a0", type=float, required=True)
    arb.add_argument("--a1", type=float, required=True)
    arb.add_argument("--b0", type=float, required=True)
    arb.add_argument("--b1", type=float, required=True)
    arb.add_argument("--fee-a-bps", type=float, default=30.0)
    arb.add_argument("--fee-b-bps", type=float, default=30.0)
    arb.add_argument("--token-in", required=True)
    arb.add_argument("--max-input", type=float, required=True)
    arb.add_argument("--steps", type=int, default=200)
    arb.add_argument("--token-in-usd", type=float, default=1.0)
    arb.add_argument("--gas-units", type=float, default=180_000.0)
    arb.add_argument("--base-fee-gwei", type=float, default=0.05)
    arb.add_argument("--priority-fee-gwei", type=float, default=0.01)
    arb.add_argument("--native-usd", type=float, default=3_000.0)
    arb.set_defaults(func=cmd_arb_v2)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
