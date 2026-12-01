# BSC new-pool discovery (GeckoTerminal)

Read-only research branch. No wallet keys, no signing, no live orders. It only
fetches public pool metadata to find fresh BSC pools **before** they reach the
trending list.

## Endpoint

```text
GET https://api.geckoterminal.com/api/v2/networks/bsc/new_pools?page=1
```

- Network-scoped GeckoTerminal public API (equivalent to CoinGecko Onchain
  `GET /onchain/networks/{network}/new_pools`).
- Returns up to **20 pools per page**.
- `page` defaults to `1`. The keyless/public API allows pages 1-10; beyond that
  requires a paid plan. `dexresearch.newpools` enforces `1 <= pages <= 10`.
- The feed only covers pools created in the **past 48 hours**.
- Responses are cached by GeckoTerminal for about one minute.
- Observed response has a single top-level `data` array. No `links` or `meta`
  were present, so pagination is done with the `page` query parameter and stops
  early on an empty page (or a null `links.next` if one ever appears).

Observed row shape (abridged; values are strings in the JSON):

```json
{
  "data": [
    {
      "id": "bsc_0x02f2902f2f0f9eff46c40ddba950cf81b249dd0f",
      "type": "pool",
      "attributes": {
        "address": "0x02f2902f2f0f9eff46c40ddba950cf81b249dd0f",
        "name": "EVAA / WBNB",
        "base_token_price_usd": "0.0000000516199975434796",
        "quote_token_price_usd": "561.39",
        "pool_created_at": "2026-12-01T15:27:49Z",
        "fdv_usd": "14453.5993112",
        "market_cap_usd": null,
        "reserve_in_usd": "28074.1123",
        "price_change_percentage": {
          "m5": "25440218.427", "h1": "25440218.427",
          "h6": "25440218.427", "h24": "25440218.427"
        },
        "transactions": {
          "h24": {"buys": 4, "sells": 0, "buyers": 2, "sellers": 0}
        },
        "volume_usd": {"m5": "0", "h1": "14034.7516792182",
                        "h6": "14034.7516792182",
                        "h24": "14034.7516792182"}
      },
      "relationships": {
        "base_token": {"data": {"id": "bsc_0xd38d..."}},
        "quote_token": {"data": {"id": "bsc_0xbb4c..."}},
        "dex": {"data": {"id": "pancakeswap_v2"}}
      }
    }
  ]
}
```

`dexresearch.newpools` maps each row onto the existing frozen
`TrendingPool` dataclass, using the same parsing conventions as
`dexresearch/trending.py`. `age_days` is derived from `pool_created_at`.

## API

`dexresearch/newpools.py`:

```python
from dexresearch.newpools import fetch_new_pools_bsc, screen_new_pools

raw = fetch_new_pools_bsc(pages=1, timeout=20.0)   # list[TrendingPool]
selected = screen_new_pools(raw)
```

- `fetch_new_pools_bsc(pages=1, timeout=20.0)` - fetches 1-10 pages, dedupes by
  pool address (pages can shift while being fetched), and skips malformed rows
  without discarding the page. A malformed top-level payload raises
  `RuntimeError`; HTTP errors propagate from `dexresearch/http.py`.
- `parse_new_pool(item, now=None)` - returns a `TrendingPool` or `None` for an
  incomplete row (missing `attributes`, null `pool_created_at`, etc.).
- `screen_new_pools(pools, ...)` - applies a maximum-age filter and then reuses
  `trending.screen_pools`, so ranking is the same (largest absolute 6h move
  first).

### Default new-pool screen

| Filter | Default | Trending default |
| --- | ---: | ---: |
| Minimum liquidity | $1,000 | $250,000 |
| Minimum 24h volume | $2,500 | $1,000,000 |
| Minimum age | 0 days | 7 days |
| Maximum age | 2 days | none |
| Absolute 6h change cap | none (`inf`) | 200% |

The change cap is disabled by default because first-trade percentage moves on
newborn pools are routinely in the millions and would reject every real
candidate. Pass `max_abs_change_h6=...` to re-enable it. All thresholds are
keyword arguments; `min_liquidity_usd=0`, `min_volume_h24=0` is useful for
pure discovery/collection.

## Live sample

Checked `2026-12-01T15:34Z` (20 rows, 20 parsed, all less than ~1 hour old):

| Pool | DEX | Liquidity | 24h volume | 6h change |
| --- | --- | ---: | ---: | ---: |
| miu / WBNB | pancakeswap_v2 | $12,357 | $6,988 | 132.3% |
| TERMINUS / WBNB | pancakeswap_v2 | $22,458 | $3,296 | 32.2% |
| ELVOUSDT / WBNB | pancakeswap_v2 | ~$0 | ~$0 | 46.4% |
| MUBARAK / BNB 0.25% | pancakeswap-infinity-clmm | ~$0 | $56 | 0% |
| ASSET / BNB 0.25% | pancakeswap-infinity-clmm | ~$0 | $56 | 0% |

- Default screen: **2 selected** (`miu / WBNB`, `TERMINUS / WBNB`).
- Trending defaults: **0 selected** (nothing is old/liquid enough yet).

The previous minute (`15:28Z`) selected `EVAA / WBNB` instead ($28,074
liquidity, $14,035 volume, 25.4M% first-trade change), which shows how quickly
the feed turns over. Selection is snapshot-dependent and can be empty.

Note: the direct API returned HTTP 429 (rate limit) from both the Windows host
and the Ubuntu VM during this check. The sample above was read from the same
endpoint through the `r.jina.ai` reader proxy; the response shape, row fields
and values are the live GeckoTerminal payload. A 429 with
`Retry-After: 0` was returned repeatedly, so integration code must treat rate
limiting as normal and back off.

## Limitations / risks

- **Rate limits.** The public API is aggressively rate limited (HTTP 429 is
  common on shared IPs). `http.get_json` retries 429/5xx with exponential
  backoff, then raises. Do not poll this in a tight loop; one request per
  minute is already at the edge for a shared IP.
- **48-hour window.** Pools older than 48h drop out, so this is a discovery
  feed, not a historical dataset.
- **Only 20 rows/page and 10 pages.** A busy launch period can push a pool off
  page 1 quickly. Pagination is a snapshot, not a complete census.
- **Thin and noisy.** Liquidity can be a few dollars; `reserve_in_usd` can be
  zero or misleading for concentrated-liquidity/Infinity pools. Volume can be
  wash trading or a single launch buy.
- **Percentage changes are not comparable.** First-trade moves are distorted
  (millions of percent). Do not rank new pools by change alone; prefer volume,
  liquidity, buyer count and an independent safety check.
- **No safety gate here.** A GeckoTerminal row says nothing about honeypots,
  mint authority, taxes or holder concentration. Any candidate must still pass
  GoPlus (`dexresearch.security`) before paper tracking.
- **OHLCV may be too short.** A pool minutes old will not have enough candles
  for the trailing/walk-forward backtests. Treat early rows as watchlist
  candidates, not validated trades.
- **Duplicate names are normal.** Several pools can share a token symbol; only
  the pool address is unique. Deduplication is by address.
- **Malformed rows are skipped silently.** A page can yield fewer than 20
  parsed pools. Check counts if completeness matters.

## Integration sketch (CLI owner)

The CLI is intentionally not modified by this branch. A future subcommand can
look like:

```python
from .newpools import fetch_new_pools_bsc, screen_new_pools

raw = fetch_new_pools_bsc(pages=args.pages)
pools = screen_new_pools(
    raw,
    min_liquidity_usd=args.min_liquidity,
    min_volume_h24=args.min_volume,
    max_age_days=args.max_age_days,
    max_abs_change_h6=args.max_change,
)[:args.limit]
```

Suggested flags mirror `trending-bsc`: `--min-liquidity 2000`,
`--min-volume 10000`, `--max-age-days 2`, `--max-change inf`, `--pages 1`,
`--limit 10`, plus the existing `--security`/`--safe-only` gate.

## Tests

`tests/test_newpools.py` uses only monkeypatched `get_json`; there is no live
network in tests. It covers parsing, malformed-row skipping, dedupe,
pagination, empty-page and `links.next` stopping, payload errors, page bounds,
and the new-pool screen defaults.
