import logging
from typing import Optional

import akshare as ak
import pandas as pd

from config import settings
from services import cache

logger = logging.getLogger(__name__)


def _safe_float(value) -> Optional[float]:
    """Attempt to convert a value to float, returning None on failure."""
    if value is None:
        return None
    try:
        v = float(value)
        if pd.isna(v):
            return None
        return v
    except (ValueError, TypeError):
        return None


def _find_column(df: pd.DataFrame, candidates: list[str]) -> Optional[str]:
    """Find the first matching column name from a list of candidates."""
    columns = list(df.columns)
    for c in candidates:
        if c in columns:
            return c
    for c in candidates:
        for col in columns:
            if c.lower() in str(col).lower():
                return col
    return None


def get_market_heatmap(
    market: str = "a", board_type: str = "industry"
) -> list[dict]:
    """Fetch sector heatmap data.

    Args:
        market: 'a' for A-shares, 'hk' for Hong Kong.
        board_type: 'industry' or 'concept' (A-shares only).

    Returns:
        List of dicts with keys: name, change_pct, leader, leader_change_pct.
    """
    cache_key = f"heatmap:{market}:{board_type}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        if market == "hk":
            df = _get_hk_heatmap()
        elif board_type == "concept":
            df = ak.stock_board_concept_name_em()
        else:
            df = ak.stock_board_industry_name_em()

        if df is None or df.empty:
            return []

        # For HK market, data is already aggregated
        if market == "hk":
            cache.set(cache_key, df, settings.cache_ttl.heatmap)
            return df

        name_col = _find_column(df, ["板块名称", "name", "BOARD_NAME"])
        change_col = _find_column(df, ["涨跌幅", "change_pct", "CHANGE_PCT"])
        leader_col = _find_column(df, ["领涨股票", "leader", "LEADER_STOCK"])
        leader_change_col = _find_column(df, [
            "领涨涨跌幅", "leader_change_pct", "LEADER_CHANGE_PCT",
        ])

        records: list[dict] = []
        for _, row in df.iterrows():
            name = str(row[name_col]) if name_col and pd.notna(row.get(name_col)) else ""
            change_pct = _safe_float(row.get(change_col)) if change_col else 0.0

            leader = None
            if leader_col and pd.notna(row.get(leader_col)):
                leader = str(row[leader_col])

            leader_change_pct = None
            if leader_change_col and pd.notna(row.get(leader_change_col)):
                leader_change_pct = _safe_float(row[leader_change_col])

            records.append({
                "name": name,
                "change_pct": change_pct if change_pct is not None else 0.0,
                "leader": leader,
                "leader_change_pct": leader_change_pct,
            })

        cache.set(cache_key, records, settings.cache_ttl.heatmap)
        return records
    except Exception:
        logger.exception(
            "Failed to fetch heatmap for market=%s board_type=%s",
            market, board_type,
        )
        return []


def _get_hk_heatmap() -> list[dict]:
    """Build a simplified sector heatmap from HK spot data.

    Since HK stocks don't have a native board/sector API like A-shares,
    we aggregate from the spot data by grouping on available sector info.
    Returns a list of dicts directly.
    """
    try:
        df = ak.stock_hk_spot_em()
        if df is None or df.empty:
            return []

        # HK spot data may not have sector info -- return top movers instead
        change_col = _find_column(df, ["涨跌幅", "change_pct"])
        name_col = _find_column(df, ["名称", "name"])

        if not change_col or not name_col:
            return []

        # Sort by absolute change and return top sectors / stocks
        df["_abs_change"] = df[change_col].apply(
            lambda x: abs(float(x)) if pd.notna(x) else 0
        )
        top = df.nlargest(30, "_abs_change")

        records: list[dict] = []
        for _, row in top.iterrows():
            records.append({
                "name": str(row[name_col]) if pd.notna(row[name_col]) else "",
                "change_pct": _safe_float(row[change_col]) or 0.0,
                "leader": None,
                "leader_change_pct": None,
            })
        return records
    except Exception:
        logger.exception("Failed to build HK heatmap")
        return []
