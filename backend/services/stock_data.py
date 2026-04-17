import logging
import threading
from typing import Optional

import akshare as ak
import pandas as pd

from config import settings
from services import cache
from utils.symbol_resolver import format_em_symbol, get_market_code

logger = logging.getLogger(__name__)

_stock_list_locks: dict = {"a": threading.Lock(), "hk": threading.Lock()}


def get_stock_list(market: str = "a") -> pd.DataFrame:
    """Fetch the full stock list for the given market, with caching.

    Thread-safe: uses a lock per market to prevent duplicate downloads.
    """
    cache_key = f"stock_list:{market}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    lock = _stock_list_locks.get(market, threading.Lock())
    with lock:
        # Double-check after acquiring lock
        cached = cache.get(cache_key)
        if cached is not None:
            return cached
        try:
            if market == "hk":
                df = ak.stock_hk_spot_em()
            else:
                df = ak.stock_zh_a_spot_em()
            if df is not None and not df.empty:
                cache.set(cache_key, df, settings.cache_ttl.stock_list)
                return df
            return pd.DataFrame()
        except Exception:
            logger.exception("Failed to fetch stock list for market=%s", market)
            return pd.DataFrame()


def search_stocks(query: str, market: str = "a") -> list[dict]:
    """Search the cached stock list by code prefix or name substring.

    Returns up to 10 matching results.
    If the stock list hasn't been preloaded yet, returns empty immediately.
    """
    if not query or not query.strip():
        return []

    query = query.strip()

    # Check cache directly (non-blocking) to avoid lock contention with preload
    cache_key = f"stock_list:{market}"
    cached = cache.get(cache_key)
    if cached is not None and not cached.empty:
        df = cached
    else:
        # Stock list not ready; fallback: if query looks like a stock code,
        # verify it exists by fetching minimal price history
        if query.isdigit() and len(query) >= 5:
            try:
                from datetime import datetime, timedelta
                end = datetime.now().strftime("%Y%m%d")
                start = (datetime.now() - timedelta(days=7)).strftime("%Y%m%d")
                if market == "hk":
                    test_df = ak.stock_hk_hist(symbol=query, period="daily",
                                               start_date=start, end_date=end, adjust="")
                else:
                    test_df = ak.stock_zh_a_hist(symbol=query, period="daily",
                                                 start_date=start, end_date=end, adjust="")
                if test_df is not None and not test_df.empty:
                    return [{"code": query, "name": query, "market": market}]
            except Exception:
                pass
        return []

    try:
        # Normalise column names -- AKShare returns Chinese headers
        code_col = None
        name_col = None
        for col in df.columns:
            col_lower = str(col).lower()
            if "代码" in col or col_lower == "code" or col_lower == "symbol":
                code_col = col
            if "名称" in col or col_lower == "name":
                name_col = col

        if code_col is None or name_col is None:
            # Fallback: assume first two columns
            code_col = df.columns[0]
            name_col = df.columns[1]

        df[code_col] = df[code_col].astype(str)
        df[name_col] = df[name_col].astype(str)

        mask = df[code_col].str.startswith(query) | df[name_col].str.contains(
            query, case=False, na=False, regex=False
        )
        matches = df[mask].head(10)

        results: list[dict] = []
        for _, row in matches.iterrows():
            results.append(
                {
                    "code": str(row[code_col]),
                    "name": str(row[name_col]),
                    "market": market,
                }
            )
        return results
    except Exception:
        logger.exception("Failed to search stocks query=%s market=%s", query, market)
        return []


def get_stock_price(
    symbol: str,
    market: str = "a",
    period: str = "daily",
    start_date: str = "",
    end_date: str = "",
    adjust: str = "qfq",
) -> list[dict]:
    """Fetch historical price data for a stock.

    Args:
        symbol: The stock code, e.g. '600036' or '00700'.
        market: 'a' or 'hk'.
        period: 'daily', 'weekly', or 'monthly'.
        start_date: Start date in YYYYMMDD format.
        end_date: End date in YYYYMMDD format.
        adjust: Adjustment type -- 'qfq' (forward), 'hfq' (backward), or '' (none).

    Returns:
        A list of price-data dicts, or an empty list on failure.
    """
    ttl = (
        settings.cache_ttl.price_daily
        if period == "daily"
        else settings.cache_ttl.price_other
    )
    cache_key = f"price:{symbol}:{market}:{period}:{start_date}:{end_date}:{adjust}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        # AKShare requires non-empty date strings; provide defaults if empty
        from datetime import datetime, timedelta
        if not end_date:
            end_date = datetime.now().strftime("%Y%m%d")
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365 * 3)).strftime("%Y%m%d")

        if market == "hk":
            df = ak.stock_hk_hist(
                symbol=symbol,
                period=period,
                start_date=start_date,
                end_date=end_date,
                adjust=adjust,
            )
        else:
            df = ak.stock_zh_a_hist(
                symbol=symbol,
                period=period,
                start_date=start_date,
                end_date=end_date,
                adjust=adjust,
            )

        if df is None or df.empty:
            return []

        # Build a normalised list of dicts
        records: list[dict] = []
        for _, row in df.iterrows():
            record: dict = {}
            for col in df.columns:
                col_str = str(col)
                if "日期" in col_str or col_str.lower() == "date":
                    record["date"] = str(row[col])
                elif "开盘" in col_str or col_str.lower() == "open":
                    record["open"] = float(row[col]) if pd.notna(row[col]) else 0.0
                elif "收盘" in col_str or col_str.lower() == "close":
                    record["close"] = float(row[col]) if pd.notna(row[col]) else 0.0
                elif "最高" in col_str or col_str.lower() == "high":
                    record["high"] = float(row[col]) if pd.notna(row[col]) else 0.0
                elif "最低" in col_str or col_str.lower() == "low":
                    record["low"] = float(row[col]) if pd.notna(row[col]) else 0.0
                elif "成交量" in col_str or col_str.lower() == "volume":
                    record["volume"] = float(row[col]) if pd.notna(row[col]) else 0.0
                elif "成交额" in col_str or col_str.lower() == "turnover":
                    record["turnover"] = float(row[col]) if pd.notna(row[col]) else None
                elif "振幅" in col_str or col_str.lower() == "amplitude":
                    record["amplitude"] = (
                        float(row[col]) if pd.notna(row[col]) else None
                    )
                elif "涨跌幅" in col_str or "change_pct" in col_str.lower():
                    record["change_pct"] = (
                        float(row[col]) if pd.notna(row[col]) else None
                    )
                elif "涨跌额" in col_str or "change_amount" in col_str.lower():
                    record["change_amount"] = (
                        float(row[col]) if pd.notna(row[col]) else None
                    )
                elif "换手率" in col_str or "turnover_rate" in col_str.lower():
                    record["turnover_rate"] = (
                        float(row[col]) if pd.notna(row[col]) else None
                    )

            # Ensure mandatory fields have defaults
            record.setdefault("date", "")
            record.setdefault("open", 0.0)
            record.setdefault("close", 0.0)
            record.setdefault("high", 0.0)
            record.setdefault("low", 0.0)
            record.setdefault("volume", 0.0)
            records.append(record)

        cache.set(cache_key, records, ttl)
        return records
    except Exception:
        logger.exception(
            "Failed to fetch price for symbol=%s market=%s period=%s",
            symbol,
            market,
            period,
        )
        return []


def get_stock_info(symbol: str, market: str = "a") -> dict:
    """Fetch basic information about an individual stock.

    Returns a dict with keys like code, name, industry, pe_ratio, etc.
    """
    cache_key = f"info:{symbol}:{market}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        df = ak.stock_individual_info_em(symbol=symbol)
        if df is None or df.empty:
            return {}

        # stock_individual_info_em returns a 2-column DataFrame: item / value
        info_map: dict = {}
        for _, row in df.iterrows():
            key = str(row.iloc[0]).strip()
            val = row.iloc[1]
            info_map[key] = val

        result: dict = {
            "code": symbol,
            "name": info_map.get("股票简称", info_map.get("name", "")),
            "market": market,
            "industry": info_map.get("行业", None),
            "total_market_cap": _safe_float(info_map.get("总市值", None)),
            "circulating_market_cap": _safe_float(info_map.get("流通市值", None)),
            "pe_ratio": _safe_float(info_map.get("市盈率(动态)", None)),
            "pb_ratio": _safe_float(info_map.get("市净率", None)),
            "extra": info_map,
        }

        cache.set(cache_key, result, settings.cache_ttl.stock_list)
        return result
    except Exception:
        logger.exception(
            "Failed to fetch stock info for symbol=%s market=%s", symbol, market
        )
        return {}


def get_fund_flow(symbol: str, market: str = "a") -> pd.DataFrame:
    """Fetch individual stock fund-flow data.

    Returns a DataFrame or an empty DataFrame on failure.
    """
    cache_key = f"fund_flow:{symbol}:{market}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        df = ak.stock_individual_fund_flow(stock=symbol, market=get_market_code(symbol))
        if df is None:
            return pd.DataFrame()
        cache.set(cache_key, df, settings.cache_ttl.price_daily)
        return df
    except Exception:
        logger.exception(
            "Failed to fetch fund flow for symbol=%s market=%s", symbol, market
        )
        return pd.DataFrame()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _safe_float(value) -> Optional[float]:
    """Attempt to convert a value to float, returning None on failure."""
    if value is None:
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None
