import logging

import akshare as ak
import pandas as pd

from config import settings
from services import cache

logger = logging.getLogger(__name__)


def get_stock_news(
    symbol: str, market: str = "a", limit: int = 20
) -> list[dict]:
    """Fetch stock-related news.

    Args:
        symbol: Stock code, e.g. '600036'.
        market: 'a' for A-shares.
        limit: Maximum number of news items to return.

    Returns:
        List of dicts with keys: title, url, source, publish_time, content.
    """
    cache_key = f"news:{symbol}:{market}:{limit}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        df = ak.stock_news_em(symbol=symbol)
        if df is None or df.empty:
            return []

        records: list[dict] = []
        for _, row in df.head(limit).iterrows():
            record: dict = {}
            for col in df.columns:
                col_str = str(col)
                if "标题" in col_str or "新闻标题" in col_str or col_str.lower() == "title":
                    record["title"] = str(row[col]) if pd.notna(row[col]) else ""
                elif "链接" in col_str or "新闻链接" in col_str or col_str.lower() == "url":
                    record["url"] = str(row[col]) if pd.notna(row[col]) else None
                elif "来源" in col_str or "文章来源" in col_str or col_str.lower() == "source":
                    record["source"] = str(row[col]) if pd.notna(row[col]) else None
                elif "时间" in col_str or "发布时间" in col_str or col_str.lower() in ("publish_time", "datetime"):
                    record["publish_time"] = str(row[col]) if pd.notna(row[col]) else None
                elif "内容" in col_str or "新闻内容" in col_str or col_str.lower() == "content":
                    record["content"] = str(row[col]) if pd.notna(row[col]) else None

            # Ensure mandatory fields have defaults
            record.setdefault("title", "")
            record.setdefault("url", None)
            record.setdefault("source", None)
            record.setdefault("publish_time", None)
            record.setdefault("content", None)
            records.append(record)

        cache.set(cache_key, records, settings.cache_ttl.news)
        return records
    except Exception:
        logger.exception(
            "Failed to fetch news for symbol=%s market=%s", symbol, market
        )
        return []
