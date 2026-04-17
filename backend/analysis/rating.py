"""Rating engine -- computes stock ratings and target prices.

Uses a five-pillar scoring system covering profitability, growth,
financial health, valuation, and market sentiment.
"""

import logging
from typing import Optional

from analysis.technical import classify_trend
from config import settings
from services import cache
from services.financial_data import (
    get_balance_data,
    get_financial_indicators,
    get_income_data,
)
from services.stock_data import get_stock_info, get_stock_price

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Pillar weights
# ---------------------------------------------------------------------------
WEIGHT_PROFITABILITY = 0.25
WEIGHT_GROWTH = 0.20
WEIGHT_FINANCIAL_HEALTH = 0.25
WEIGHT_VALUATION = 0.20
WEIGHT_SENTIMENT = 0.10

# Typical benchmarks for A-share market
TYPICAL_PE = 15.0
TYPICAL_PB = 1.5


def compute_rating(
    symbol: str,
    market: str = "a",
) -> dict:
    """Compute stock rating and target price.

    Fetches all needed data internally.

    Returns:
        Dictionary with keys: rating, score, target_price, current_price,
        upside_pct, breakdown.
    """
    cache_key = f"rating:{symbol}:{market}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    # ------------------------------------------------------------------
    # Fetch data
    # ------------------------------------------------------------------
    stock_info = get_stock_info(symbol=symbol, market=market)
    indicators = get_financial_indicators(symbol)
    income_data = get_income_data(symbol=symbol, market=market, freq="yearly")
    balance_data = get_balance_data(symbol=symbol, market=market, freq="yearly")
    price_data = get_stock_price(symbol=symbol, market=market, period="daily", adjust="qfq")

    pe_ratio = stock_info.get("pe_ratio")
    pb_ratio = stock_info.get("pb_ratio")

    # Current price
    current_price: Optional[float] = None
    if price_data:
        current_price = price_data[-1].get("close")

    # ------------------------------------------------------------------
    # 1. PROFITABILITY (25%)
    # ------------------------------------------------------------------
    prof_score, prof_detail = _score_profitability(indicators)

    # ------------------------------------------------------------------
    # 2. GROWTH (20%)
    # ------------------------------------------------------------------
    growth_score, growth_detail = _score_growth(indicators, income_data)

    # ------------------------------------------------------------------
    # 3. FINANCIAL HEALTH (25%)
    # ------------------------------------------------------------------
    health_score, health_detail = _score_financial_health(indicators, balance_data)

    # ------------------------------------------------------------------
    # 4. VALUATION (20%)
    # ------------------------------------------------------------------
    val_score, val_detail = _score_valuation(pe_ratio, pb_ratio)

    # ------------------------------------------------------------------
    # 5. MARKET SENTIMENT (10%)
    # ------------------------------------------------------------------
    sent_score, sent_detail = _score_sentiment(price_data)

    # ------------------------------------------------------------------
    # Total score
    # ------------------------------------------------------------------
    total_score = (
        prof_score * WEIGHT_PROFITABILITY
        + growth_score * WEIGHT_GROWTH
        + health_score * WEIGHT_FINANCIAL_HEALTH
        + val_score * WEIGHT_VALUATION
        + sent_score * WEIGHT_SENTIMENT
    )
    total_score = int(round(total_score))
    total_score = max(0, min(100, total_score))

    # Rating letter
    if total_score >= 80:
        rating = "A"
    elif total_score >= 65:
        rating = "B"
    elif total_score >= 50:
        rating = "C"
    elif total_score >= 35:
        rating = "D"
    else:
        rating = "F"

    # ------------------------------------------------------------------
    # Target price estimation
    # ------------------------------------------------------------------
    target_price = _compute_target_price(
        pe_ratio, pb_ratio, current_price, stock_info, income_data, balance_data,
    )

    # Upside percentage
    upside_pct: Optional[float] = None
    if current_price and current_price > 0 and target_price["mid"] is not None:
        upside_pct = round(
            (target_price["mid"] - current_price) / current_price * 100, 2
        )

    breakdown = {
        "profitability": {"score": int(round(prof_score)), "details": prof_detail},
        "growth": {"score": int(round(growth_score)), "details": growth_detail},
        "financial_health": {"score": int(round(health_score)), "details": health_detail},
        "valuation": {"score": int(round(val_score)), "details": val_detail},
        "market_sentiment": {"score": int(round(sent_score)), "details": sent_detail},
    }

    result = {
        "rating": rating,
        "score": total_score,
        "target_price": target_price,
        "current_price": current_price,
        "upside_pct": upside_pct,
        "breakdown": breakdown,
    }

    cache.set(cache_key, result, settings.cache_ttl.analysis)
    return result


# ---------------------------------------------------------------------------
# Pillar scoring helpers
# ---------------------------------------------------------------------------


def _tier_score(value: Optional[float], thresholds: list[tuple[float, int]], default: int = 30) -> int:
    """Score a value against descending threshold tiers.

    Args:
        value: The metric value, or None.
        thresholds: List of (threshold, score) tuples, checked in order.
            The first threshold that the value meets or exceeds is used.
        default: Score when value is None or below all thresholds.

    Returns:
        Score (0-100).
    """
    if value is None:
        return default
    for threshold, score in thresholds:
        if value >= threshold:
            return score
    return default


def _score_profitability(indicators: dict) -> tuple[int, str]:
    """Score profitability pillar (0-100)."""
    roe = indicators.get("roe")
    net_margin = indicators.get("net_profit_margin")

    roe_score = _tier_score(roe, [(15, 90), (10, 70), (5, 50)])
    margin_score = _tier_score(net_margin, [(20, 90), (10, 70), (5, 50)])

    combined = int(round(0.6 * roe_score + 0.4 * margin_score))

    details_parts: list[str] = []
    if roe is not None:
        details_parts.append(f"ROE {roe:.1f}%")
    else:
        details_parts.append("ROE 数据缺失")
    if net_margin is not None:
        details_parts.append(f"净利率 {net_margin:.1f}%")
    else:
        details_parts.append("净利率数据缺失")

    return combined, "，".join(details_parts)


def _score_growth(indicators: dict, income_data: list[dict]) -> tuple[int, str]:
    """Score growth pillar (0-100)."""
    rev_growth = indicators.get("revenue_growth")
    profit_growth = indicators.get("profit_growth")

    # Try to fill from income data if indicators are missing
    if (rev_growth is None or profit_growth is None) and income_data and len(income_data) >= 1:
        latest = income_data[0]
        if rev_growth is None:
            rev_growth = latest.get("revenue_yoy")
        if profit_growth is None:
            profit_growth = latest.get("net_profit_yoy")

    rev_score = _tier_score(rev_growth, [(20, 90), (10, 70), (0, 50)])
    profit_score = _tier_score(profit_growth, [(20, 90), (10, 70), (0, 50)])

    combined = int(round(0.5 * rev_score + 0.5 * profit_score))

    details_parts: list[str] = []
    if rev_growth is not None:
        details_parts.append(f"营收增长 {rev_growth:.1f}%")
    else:
        details_parts.append("营收增长数据缺失")
    if profit_growth is not None:
        details_parts.append(f"利润增长 {profit_growth:.1f}%")
    else:
        details_parts.append("利润增长数据缺失")

    return combined, "，".join(details_parts)


def _score_financial_health(indicators: dict, balance_data: list[dict]) -> tuple[int, str]:
    """Score financial health pillar (0-100)."""
    debt_ratio = indicators.get("debt_to_asset_ratio")
    current_ratio = indicators.get("current_ratio")

    # Try to fill debt_ratio from balance sheet if missing
    if debt_ratio is None and balance_data and len(balance_data) >= 1:
        debt_ratio = balance_data[0].get("debt_ratio")

    # For debt ratio, lower is better -- invert the comparison
    if debt_ratio is not None:
        if debt_ratio < 30:
            debt_score = 90
        elif debt_ratio < 50:
            debt_score = 70
        elif debt_ratio < 70:
            debt_score = 50
        else:
            debt_score = 30
    else:
        debt_score = 30

    current_score = _tier_score(current_ratio, [(2.0, 90), (1.5, 70), (1.0, 50)])

    combined = int(round(0.5 * debt_score + 0.5 * current_score))

    details_parts: list[str] = []
    if debt_ratio is not None:
        details_parts.append(f"资产负债率 {debt_ratio:.1f}%")
    else:
        details_parts.append("资产负债率数据缺失")
    if current_ratio is not None:
        details_parts.append(f"流动比率 {current_ratio:.2f}")
    else:
        details_parts.append("流动比率数据缺失")

    return combined, "，".join(details_parts)


def _score_valuation(pe: Optional[float], pb: Optional[float]) -> tuple[int, str]:
    """Score valuation pillar (0-100). Lower PE/PB is better."""
    # PE scoring -- lower is better
    if pe is not None and pe > 0:
        if pe < 10:
            pe_score = 90
        elif pe < 15:
            pe_score = 70
        elif pe < 25:
            pe_score = 50
        else:
            pe_score = 30
    else:
        pe_score = 30

    # PB scoring -- lower is better
    if pb is not None and pb > 0:
        if pb < 1.0:
            pb_score = 90
        elif pb < 1.5:
            pb_score = 70
        elif pb < 3.0:
            pb_score = 50
        else:
            pb_score = 30
    else:
        pb_score = 30

    combined = int(round(0.5 * pe_score + 0.5 * pb_score))

    details_parts: list[str] = []
    if pe is not None:
        details_parts.append(f"PE {pe:.1f}")
    else:
        details_parts.append("PE 数据缺失")
    if pb is not None:
        details_parts.append(f"PB {pb:.2f}")
    else:
        details_parts.append("PB 数据缺失")

    return combined, "，".join(details_parts)


def _score_sentiment(price_data: Optional[list[dict]]) -> tuple[int, str]:
    """Score market sentiment pillar (0-100) based on recent trend and volume."""
    if not price_data or len(price_data) < 20:
        return 50, "行情数据不足，默认中性"

    closes = [d["close"] for d in price_data]
    highs = [d["high"] for d in price_data]
    lows = [d["low"] for d in price_data]

    trend = classify_trend(closes, highs, lows)
    classification = trend.get("classification", "sideways")
    strength = trend.get("strength", 0)

    # Map trend to a base score
    if classification == "uptrend":
        base = 70
    elif classification == "downtrend":
        base = 30
    else:
        base = 50

    # Adjust by ADX strength: strong trend amplifies the base direction
    # strength is 0-100 (ADX), normalize to adjustment factor
    if classification == "uptrend":
        adjustment = min(strength, 100) * 0.3  # up to +30
    elif classification == "downtrend":
        adjustment = -min(strength, 100) * 0.2  # down to -20
    else:
        adjustment = 0

    score = int(round(base + adjustment))
    score = max(0, min(100, score))

    trend_map = {"uptrend": "上升趋势", "downtrend": "下降趋势", "sideways": "横盘整理"}
    trend_cn = trend_map.get(classification, "未知")

    detail = f"{trend_cn}，趋势强度 {strength}"

    return score, detail


# ---------------------------------------------------------------------------
# Target price computation
# ---------------------------------------------------------------------------


def _compute_target_price(
    pe: Optional[float],
    pb: Optional[float],
    current_price: Optional[float],
    stock_info: dict,
    income_data: list[dict],
    balance_data: list[dict],
) -> dict:
    """Estimate target price using PE-based and PB-based methods.

    Returns dict with keys: low, mid, high (all Optional[float]).
    """
    default = {"low": None, "mid": None, "high": None}

    if not current_price or current_price <= 0:
        return default

    target_pe: Optional[float] = None
    target_pb: Optional[float] = None

    # ------------------------------------------------------------------
    # Method 1: PE-based target
    # ------------------------------------------------------------------
    # Estimate EPS from current price and PE
    if pe is not None and pe > 0:
        eps = current_price / pe
        fair_pe = TYPICAL_PE
        target_pe = round(eps * fair_pe, 2)

    # ------------------------------------------------------------------
    # Method 2: PB-based target
    # ------------------------------------------------------------------
    # Estimate BPS from current price and PB
    if pb is not None and pb > 0:
        bps = current_price / pb
        fair_pb = TYPICAL_PB
        target_pb = round(bps * fair_pb, 2)

    # ------------------------------------------------------------------
    # Combine
    # ------------------------------------------------------------------
    if target_pe is not None and target_pb is not None:
        target_mid = round(0.6 * target_pe + 0.4 * target_pb, 2)
    elif target_pe is not None:
        target_mid = target_pe
    elif target_pb is not None:
        target_mid = target_pb
    else:
        return default

    target_low = round(target_mid * 0.9, 2)
    target_high = round(target_mid * 1.1, 2)

    return {
        "low": target_low,
        "mid": target_mid,
        "high": target_high,
    }
