"""Read-only BSC new-pool discovery (GeckoTerminal).

GeckoTerminal's ``new_pools`` endpoint returns pools created in the last
48 hours.  It is useful as an earlier discovery source than
``trending_pools``, at the cost of much thinner/noisier data.
"""
from __future__ import annotations

from datetime import datetime, timezone

from .http import get_json
from .trending import TrendingPool, parse_pool, screen_pools

NEW_POOLS_BSC = "https://api.geckoterminal.com/api/v2/networks/bsc/new_pools"
MAX_PAGES = 10  # public API limit; beyond this needs a paid plan

# New pools are thin by definition, so these are intentionally below the
# trending defaults (250k liquidity / 1M volume / 7 days old).  The 6h change
# cap is disabled: first-trade percentage moves on newborn pools are routinely
# in the millions and would reject every real candidate.
DEFAULT_MIN_LIQUIDITY_USD = 1_000.0
DEFAULT_MIN_VOLUME_H24 = 2_500.0
DEFAULT_MIN_AGE_DAYS = 0.0
DEFAULT_MAX_AGE_DAYS = 2.0
DEFAULT_MAX_ABS_CHANGE_H6 = float("inf")


def parse_new_pool(item: dict,
                   now: datetime | None = None) -> TrendingPool | None:
    """Parse one GeckoTerminal pool row, returning None if it is malformed.

    The new-pools feed occasionally contains incomplete rows (for example a
    null ``pool_created_at``).  A single bad row should not discard the whole
    page, so parsing failures are skipped here rather than propagated.
    """
    if not isinstance(item, dict):
        return None
    try:
        return parse_pool(item, now=now)
    except (AttributeError, KeyError, TypeError, ValueError):
        return None


def fetch_new_pools_bsc(pages: int = 1,
                        timeout: float = 20.0) -> list[TrendingPool]:
    """Fetch the newest BSC pools, up to ``pages`` * 20 rows.

    Deduplicates by pool address because pages can shift while being fetched.
    A malformed individual row is skipped; a malformed top-level payload
    raises RuntimeError.
    """
    if pages < 1:
        raise ValueError("pages must be >= 1")
    if pages > MAX_PAGES:
        raise ValueError(f"pages must be <= {MAX_PAGES} on the public API")
    now = datetime.now(timezone.utc)
    merged: dict[str, TrendingPool] = {}
    for page in range(1, pages + 1):
        url = f"{NEW_POOLS_BSC}?page={page}"
        data = get_json(url, headers={"Accept": "application/json"},
                        timeout=timeout)
        rows = data.get("data") if isinstance(data, dict) else None
        if not isinstance(rows, list):
            raise RuntimeError(
                "GeckoTerminal returned an unexpected new-pools payload")
        if not rows:
            break
        for item in rows:
            pool = parse_new_pool(item, now=now)
            if pool is None:
                continue
            key = pool.address or f"{pool.dex}:{pool.name}:{pool.base_address}"
            merged.setdefault(key, pool)
        links = data.get("links")
        if isinstance(links, dict) and "next" in links and not links["next"]:
            break
    return list(merged.values())


def screen_new_pools(
        pools: list[TrendingPool],
        min_liquidity_usd: float = DEFAULT_MIN_LIQUIDITY_USD,
        min_volume_h24: float = DEFAULT_MIN_VOLUME_H24,
        min_age_days: float = DEFAULT_MIN_AGE_DAYS,
        max_age_days: float = DEFAULT_MAX_AGE_DAYS,
        max_abs_change_h6: float = DEFAULT_MAX_ABS_CHANGE_H6,
) -> list[TrendingPool]:
    """Apply trending-style filters with new-pool defaults.

    ``screen_pools`` has no maximum-age filter, so stale rows are removed
    first.  Ranking is inherited from ``screen_pools`` (largest absolute 6h
    move first).
    """
    if max_age_days < min_age_days:
        raise ValueError("max_age_days must be >= min_age_days")
    fresh = [pool for pool in pools if pool.age_days <= max_age_days]
    return screen_pools(
        fresh,
        min_liquidity_usd=min_liquidity_usd,
        min_volume_h24=min_volume_h24,
        min_age_days=min_age_days,
        max_abs_change_h6=max_abs_change_h6,
    )
