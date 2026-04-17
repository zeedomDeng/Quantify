import logging
from typing import Optional

import akshare as ak
import pandas as pd

from config import settings
from services import cache
from utils.symbol_resolver import format_em_symbol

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
    """Find the first matching column name from a list of candidates.

    Performs exact match first, then case-insensitive substring match.
    """
    columns = list(df.columns)
    # Exact match
    for c in candidates:
        if c in columns:
            return c
    # Substring / case-insensitive match
    for c in candidates:
        for col in columns:
            if c.lower() in str(col).lower():
                return col
    return None


def get_income_data(
    symbol: str, market: str = "a", freq: str = "yearly"
) -> list[dict]:
    """Fetch income statement data.

    Args:
        symbol: Stock code, e.g. '600036'.
        market: 'a' for A-shares.
        freq: 'yearly' or 'quarterly'.

    Returns:
        List of dicts with keys: report_date, revenue, net_profit,
        operating_profit, total_profit, revenue_yoy, net_profit_yoy,
        gross_margin, net_margin.
    """
    cache_key = f"income:{symbol}:{market}:{freq}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        em_symbol = format_em_symbol(symbol)
        if freq == "quarterly":
            df = ak.stock_profit_sheet_by_quarterly_em(symbol=em_symbol)
        else:
            df = ak.stock_profit_sheet_by_yearly_em(symbol=em_symbol)

        if df is None or df.empty:
            return []

        # Identify columns -- handle both Chinese and English names
        date_col = _find_column(df, [
            "REPORT_DATE_NAME", "REPORT_DATE", "报告日期",
        ])
        revenue_col = _find_column(df, [
            "OPERATE_INCOME", "营业收入",
        ])
        net_profit_col = _find_column(df, [
            "NETPROFIT", "净利润", "PARENT_NETPROFIT",
        ])
        operating_profit_col = _find_column(df, [
            "OPERATE_PROFIT", "营业利润",
        ])
        total_profit_col = _find_column(df, [
            "TOTAL_PROFIT", "利润总额",
        ])
        revenue_yoy_col = _find_column(df, [
            "OPERATE_INCOME_YOY", "营业收入同比增长率",
        ])
        net_profit_yoy_col = _find_column(df, [
            "NETPROFIT_YOY", "净利润同比增长率",
        ])

        records: list[dict] = []
        for _, row in df.iterrows():
            report_date = str(row[date_col]) if date_col else ""
            revenue = _safe_float(row.get(revenue_col)) if revenue_col else None
            net_profit = _safe_float(row.get(net_profit_col)) if net_profit_col else None

            # Compute margins when possible
            gross_margin = None
            net_margin = None
            if revenue and revenue != 0:
                # Gross margin requires cost of revenue; approximate with operating profit
                op_profit = _safe_float(
                    row.get(operating_profit_col)
                ) if operating_profit_col else None
                if op_profit is not None:
                    gross_margin = round(op_profit / revenue * 100, 2)
                if net_profit is not None:
                    net_margin = round(net_profit / revenue * 100, 2)

            records.append({
                "report_date": report_date,
                "revenue": revenue,
                "revenue_yoy": (
                    _safe_float(row.get(revenue_yoy_col))
                    if revenue_yoy_col else None
                ),
                "net_profit": net_profit,
                "net_profit_yoy": (
                    _safe_float(row.get(net_profit_yoy_col))
                    if net_profit_yoy_col else None
                ),
                "gross_margin": gross_margin,
                "net_margin": net_margin,
            })

        cache.set(cache_key, records, settings.cache_ttl.financial)
        return records
    except Exception:
        logger.exception(
            "Failed to fetch income data for symbol=%s market=%s freq=%s",
            symbol, market, freq,
        )
        return []


def get_balance_data(
    symbol: str, market: str = "a", freq: str = "yearly"
) -> list[dict]:
    """Fetch balance sheet data.

    Args:
        symbol: Stock code, e.g. '600036'.
        market: 'a' for A-shares.
        freq: 'yearly' or 'report' (quarterly reports).

    Returns:
        List of dicts with keys: report_date, total_assets,
        total_liabilities, total_equity, debt_ratio.
    """
    cache_key = f"balance:{symbol}:{market}:{freq}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        em_symbol = format_em_symbol(symbol)
        if freq in ("report", "quarterly"):
            df = ak.stock_balance_sheet_by_report_em(symbol=em_symbol)
        else:
            df = ak.stock_balance_sheet_by_yearly_em(symbol=em_symbol)

        if df is None or df.empty:
            return []

        date_col = _find_column(df, [
            "REPORT_DATE_NAME", "REPORT_DATE", "报告日期",
        ])
        total_assets_col = _find_column(df, [
            "TOTAL_ASSETS", "资产总计",
        ])
        total_liabilities_col = _find_column(df, [
            "TOTAL_LIABILITIES", "负债合计",
        ])
        total_equity_col = _find_column(df, [
            "TOTAL_EQUITY", "TOTAL_PARENT_EQUITY",
            "所有者权益合计", "股东权益合计",
        ])

        records: list[dict] = []
        for _, row in df.iterrows():
            report_date = str(row[date_col]) if date_col else ""
            total_assets = (
                _safe_float(row.get(total_assets_col))
                if total_assets_col else None
            )
            total_liabilities = (
                _safe_float(row.get(total_liabilities_col))
                if total_liabilities_col else None
            )
            total_equity = (
                _safe_float(row.get(total_equity_col))
                if total_equity_col else None
            )

            # Compute debt ratio
            debt_ratio = None
            if total_assets and total_assets != 0 and total_liabilities is not None:
                debt_ratio = round(total_liabilities / total_assets * 100, 2)

            records.append({
                "report_date": report_date,
                "total_assets": total_assets,
                "total_liabilities": total_liabilities,
                "total_equity": total_equity,
                "debt_ratio": debt_ratio,
            })

        cache.set(cache_key, records, settings.cache_ttl.financial)
        return records
    except Exception:
        logger.exception(
            "Failed to fetch balance data for symbol=%s market=%s freq=%s",
            symbol, market, freq,
        )
        return []


def get_financial_indicators(symbol: str) -> dict:
    """Fetch key financial analysis indicators.

    Uses ak.stock_financial_analysis_indicator to retrieve the latest
    available financial ratios and returns a flat dict.
    """
    cache_key = f"fin_indicators:{symbol}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        df = ak.stock_financial_analysis_indicator(symbol=symbol)
        if df is None or df.empty:
            return {}

        # Take the most recent row
        latest = df.iloc[0]

        def _col_val(*names: str) -> Optional[float]:
            for name in names:
                col = _find_column(df, [name])
                if col and pd.notna(latest.get(col)):
                    return _safe_float(latest[col])
            return None

        result = {
            "roe": _col_val("净资产收益率", "ROE"),
            "net_profit_margin": _col_val("销售净利率", "NET_PROFIT_MARGIN"),
            "revenue_growth": _col_val("营业收入增长率", "主营业务收入增长率", "REVENUE_GROWTH"),
            "profit_growth": _col_val("净利润增长率", "PROFIT_GROWTH"),
            "debt_to_asset_ratio": _col_val("资产负债率", "DEBT_ASSET_RATIO"),
            "current_ratio": _col_val("流动比率", "CURRENT_RATIO"),
        }

        cache.set(cache_key, result, settings.cache_ttl.financial)
        return result
    except Exception:
        logger.exception(
            "Failed to fetch financial indicators for symbol=%s", symbol
        )
        return {}
