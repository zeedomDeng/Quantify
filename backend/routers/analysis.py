"""Analysis router -- technical, volume, recommendation, and rating endpoints."""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from analysis.institutional import analyze_institutional
from analysis.rating import compute_rating
from analysis.recommendation import generate_recommendation
from analysis.technical import (
    classify_trend,
    compute_macd,
    compute_moving_averages,
    compute_rsi,
)
from analysis.volume import analyze_volume
from config import settings
from models.schemas import (
    InstitutionalData,
    MACDData,
    RatingResponse,
    RecommendationResponse,
    TechnicalResponse,
    TrendData,
    VolumeResponse,
)
from services import cache
from services.stock_data import get_fund_flow, get_stock_price

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/stock", tags=["analysis"])


@router.get("/{symbol}/analysis/technical", response_model=TechnicalResponse)
def technical_analysis(
    symbol: str,
    market: str = Query("a", description="Market: 'a' or 'hk'"),
    days: int = Query(120, description="Number of trading days to analyze", ge=10, le=500),
) -> TechnicalResponse:
    """Compute technical analysis indicators for a stock.

    Fetches price data and fund-flow data, then runs MACD, RSI, moving
    averages, trend classification, and institutional flow analysis.
    """
    cache_key = f"analysis:technical:{symbol}:{market}:{days}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    # Fetch price data -- request extra days so MAs have enough look-back
    price_data = get_stock_price(
        symbol=symbol,
        market=market,
        period="daily",
        adjust="qfq",
    )

    if not price_data:
        raise HTTPException(
            status_code=404,
            detail=f"No price data found for {symbol}",
        )

    # Take only the requested number of days (from the end)
    # But keep extra for MA60 warm-up if available
    total_needed = days + 60  # extra for MA60 warm-up
    if len(price_data) > total_needed:
        working_data = price_data[-total_needed:]
    else:
        working_data = price_data

    dates = [d["date"] for d in working_data]
    closes = [d["close"] for d in working_data]
    highs = [d["high"] for d in working_data]
    lows = [d["low"] for d in working_data]

    # -- MACD --
    macd_result = compute_macd(closes)
    macd_list: list[MACDData] = []
    if macd_result["dif"]:
        # Only return the last `days` entries
        start_idx = max(0, len(dates) - days)
        for i in range(start_idx, len(dates)):
            macd_list.append(
                MACDData(
                    date=dates[i],
                    dif=round(macd_result["dif"][i], 4) if i < len(macd_result["dif"]) else None,
                    dea=round(macd_result["dea"][i], 4) if i < len(macd_result["dea"]) else None,
                    macd=round(macd_result["histogram"][i], 4)
                    if i < len(macd_result["histogram"])
                    else None,
                )
            )

    # -- Moving Averages + Trend --
    mas = compute_moving_averages(closes)
    trend_list: list[TrendData] = []
    start_idx = max(0, len(dates) - days)
    for i in range(start_idx, len(dates)):
        trend_list.append(
            TrendData(
                date=dates[i],
                ma5=mas["ma5"][i],
                ma10=mas["ma10"][i],
                ma20=mas["ma20"][i],
                ma60=mas["ma60"][i],
                close=closes[i],
            )
        )

    # -- Fund Flow / Institutional Analysis --
    fund_flow_list: list[InstitutionalData] = []
    try:
        fund_flow_df = get_fund_flow(symbol=symbol, market=market)
        if fund_flow_df is not None and not fund_flow_df.empty:
            # Parse fund flow data into response models
            for _, row in fund_flow_df.tail(days).iterrows():
                inst_data = _parse_fund_flow_row(row, fund_flow_df.columns)
                fund_flow_list.append(inst_data)
    except Exception:
        logger.warning("Could not fetch fund flow for %s, continuing without it", symbol)

    response = TechnicalResponse(
        code=symbol,
        macd=macd_list,
        trend=trend_list,
        fund_flow=fund_flow_list,
    )

    cache.set(cache_key, response, settings.cache_ttl.analysis)
    return response


@router.get("/{symbol}/analysis/volume", response_model=VolumeResponse)
def volume_analysis(
    symbol: str,
    market: str = Query("a", description="Market: 'a' or 'hk'"),
    days: int = Query(60, description="Number of trading days to analyze", ge=5, le=250),
) -> VolumeResponse:
    """Analyze volume patterns for a stock."""
    cache_key = f"analysis:volume:{symbol}:{market}:{days}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    price_data = get_stock_price(
        symbol=symbol,
        market=market,
        period="daily",
        adjust="qfq",
    )

    if not price_data:
        raise HTTPException(
            status_code=404,
            detail=f"No price data found for {symbol}",
        )

    # Use last `days` entries
    working_data = price_data[-days:] if len(price_data) > days else price_data

    volume_result = analyze_volume(working_data)

    response = VolumeResponse(code=symbol, data=[volume_result])

    cache.set(cache_key, response, settings.cache_ttl.analysis)
    return response


@router.get("/{symbol}/analysis/recommendation", response_model=RecommendationResponse)
def recommendation_analysis(
    symbol: str,
    market: str = Query("a", description="Market: 'a' or 'hk'"),
) -> RecommendationResponse:
    """Generate buy/sell/hold recommendation for a stock.

    Combines MACD, trend, institutional flow, volume, valuation, and RSI
    signals into a composite score.
    """
    try:
        result = generate_recommendation(symbol=symbol, market=market)
    except Exception:
        logger.exception("Recommendation engine failed for %s", symbol)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate recommendation for {symbol}",
        )

    return RecommendationResponse(
        code=symbol,
        action=result["action"],
        confidence=result["confidence"],
        score=result["score"],
        reasons=result["reasons"],
        summary=result["summary"],
    )


@router.get("/{symbol}/analysis/rating", response_model=RatingResponse)
def rating_analysis(
    symbol: str,
    market: str = Query("a", description="Market: 'a' or 'hk'"),
) -> RatingResponse:
    """Compute stock rating and target price.

    Uses a five-pillar scoring system: profitability, growth, financial
    health, valuation, and market sentiment.
    """
    try:
        result = compute_rating(symbol=symbol, market=market)
    except Exception:
        logger.exception("Rating engine failed for %s", symbol)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to compute rating for {symbol}",
        )

    return RatingResponse(
        code=symbol,
        rating=result["rating"],
        score=result["score"],
        target_price=result["target_price"],
        current_price=result["current_price"],
        upside_pct=result["upside_pct"],
        breakdown=result["breakdown"],
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _parse_fund_flow_row(row, columns) -> InstitutionalData:
    """Parse a single fund-flow DataFrame row into an InstitutionalData model."""
    date_val = None
    main_net = None
    main_net_pct = None
    super_large_net = None
    large_net = None
    medium_net = None
    small_net = None

    for col in columns:
        col_str = str(col)
        val = row[col]

        if "日期" in col_str or col_str.lower() == "date":
            date_val = str(val)
        elif "主力净流入" in col_str and "净额" in col_str and "占比" not in col_str:
            main_net = _safe_float(val)
        elif "主力净流入" in col_str and "占比" in col_str:
            main_net_pct = _safe_float(val)
        elif "超大单净流入" in col_str and "净额" in col_str and "占比" not in col_str:
            super_large_net = _safe_float(val)
        elif "大单净流入" in col_str and "净额" in col_str and "超" not in col_str and "占比" not in col_str:
            large_net = _safe_float(val)
        elif "中单净流入" in col_str and "净额" in col_str and "占比" not in col_str:
            medium_net = _safe_float(val)
        elif "小单净流入" in col_str and "净额" in col_str and "占比" not in col_str:
            small_net = _safe_float(val)

    return InstitutionalData(
        date=date_val or "",
        main_net_inflow=main_net,
        main_net_inflow_pct=main_net_pct,
        super_large_net_inflow=super_large_net,
        large_net_inflow=large_net,
        medium_net_inflow=medium_net,
        small_net_inflow=small_net,
    )


def _safe_float(value) -> Optional[float]:
    """Convert a value to float, returning None on failure."""
    if value is None:
        return None
    try:
        import math

        f = float(value)
        return None if math.isnan(f) else f
    except (ValueError, TypeError):
        return None
