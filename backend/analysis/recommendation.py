"""Recommendation engine -- generates buy/sell/hold recommendations.

Combines signals from technical analysis, volume analysis, institutional
flow, and fundamental valuation into a single composite score.
"""

import logging
from typing import Optional

from analysis.institutional import analyze_institutional
from analysis.technical import classify_trend, compute_macd, compute_rsi
from analysis.volume import analyze_volume
from config import settings
from services import cache
from services.financial_data import get_financial_indicators
from services.stock_data import get_fund_flow, get_stock_info, get_stock_price

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Weights for each factor
# ---------------------------------------------------------------------------
WEIGHT_MACD = 0.20
WEIGHT_TREND = 0.20
WEIGHT_INSTITUTIONAL = 0.20
WEIGHT_VOLUME = 0.15
WEIGHT_VALUATION = 0.15
WEIGHT_RSI = 0.10

# Typical average PE for A-share market
TYPICAL_PE = 15.0


def generate_recommendation(
    symbol: str,
    market: str = "a",
) -> dict:
    """Generate buy/sell/hold recommendation by combining all analysis signals.

    Fetches all needed data internally (price, fund flow, financial indicators).

    Returns:
        Dictionary with keys: action, confidence, score, reasons, summary.
    """
    cache_key = f"recommendation:{symbol}:{market}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    reasons: list[dict] = []

    # ------------------------------------------------------------------
    # Fetch data
    # ------------------------------------------------------------------
    price_data = get_stock_price(symbol=symbol, market=market, period="daily", adjust="qfq")
    stock_info = get_stock_info(symbol=symbol, market=market)
    indicators = get_financial_indicators(symbol)

    closes: list[float] = []
    highs: list[float] = []
    lows: list[float] = []
    if price_data:
        closes = [d["close"] for d in price_data]
        highs = [d["high"] for d in price_data]
        lows = [d["low"] for d in price_data]

    # ------------------------------------------------------------------
    # 1. MACD signal (weight 0.20)
    # ------------------------------------------------------------------
    macd_score = _score_macd(closes)
    reasons.append({
        "factor": "MACD信号",
        "direction": _direction_label(macd_score),
        "weight": WEIGHT_MACD,
        "score": macd_score,
    })

    # ------------------------------------------------------------------
    # 2. Trend classification (weight 0.20)
    # ------------------------------------------------------------------
    trend_score = _score_trend(closes, highs, lows)
    reasons.append({
        "factor": "趋势分析",
        "direction": _direction_label(trend_score),
        "weight": WEIGHT_TREND,
        "score": trend_score,
    })

    # ------------------------------------------------------------------
    # 3. Institutional flow (weight 0.20)
    # ------------------------------------------------------------------
    inst_score = _score_institutional(symbol, market, price_data)
    reasons.append({
        "factor": "主力资金",
        "direction": _direction_label(inst_score),
        "weight": WEIGHT_INSTITUTIONAL,
        "score": inst_score,
    })

    # ------------------------------------------------------------------
    # 4. Volume signal (weight 0.15)
    # ------------------------------------------------------------------
    vol_score = _score_volume(price_data)
    reasons.append({
        "factor": "量价关系",
        "direction": _direction_label(vol_score),
        "weight": WEIGHT_VOLUME,
        "score": vol_score,
    })

    # ------------------------------------------------------------------
    # 5. Valuation (weight 0.15)
    # ------------------------------------------------------------------
    val_score = _score_valuation(stock_info)
    reasons.append({
        "factor": "估值水平",
        "direction": _direction_label(val_score),
        "weight": WEIGHT_VALUATION,
        "score": val_score,
    })

    # ------------------------------------------------------------------
    # 6. RSI (weight 0.10)
    # ------------------------------------------------------------------
    rsi_score = _score_rsi(closes)
    reasons.append({
        "factor": "RSI指标",
        "direction": _direction_label(rsi_score),
        "weight": WEIGHT_RSI,
        "score": rsi_score,
    })

    # ------------------------------------------------------------------
    # Composite score
    # ------------------------------------------------------------------
    composite = (
        macd_score * WEIGHT_MACD
        + trend_score * WEIGHT_TREND
        + inst_score * WEIGHT_INSTITUTIONAL
        + vol_score * WEIGHT_VOLUME
        + val_score * WEIGHT_VALUATION
        + rsi_score * WEIGHT_RSI
    )

    # Clamp to [-1, 1]
    composite = max(-1.0, min(1.0, composite))

    # Decision
    if composite > 0.3:
        action = "buy"
        confidence = min(composite, 1.0)
    elif composite < -0.3:
        action = "sell"
        confidence = min(abs(composite), 1.0)
    else:
        action = "hold"
        confidence = 1.0 - abs(composite)

    confidence = round(confidence, 4)
    composite = round(composite, 4)

    summary = _build_summary(action, confidence, composite, reasons)

    result = {
        "action": action,
        "confidence": confidence,
        "score": composite,
        "reasons": reasons,
        "summary": summary,
    }

    cache.set(cache_key, result, settings.cache_ttl.analysis)
    return result


# ---------------------------------------------------------------------------
# Individual factor scoring helpers
# ---------------------------------------------------------------------------


def _score_macd(closes: list[float]) -> float:
    """Score from -1 to +1 based on MACD state."""
    if len(closes) < 26:
        return 0.0

    macd = compute_macd(closes)
    crossover = macd.get("crossover")
    trend = macd.get("trend", "neutral")
    histogram = macd.get("histogram", [])

    if crossover == "golden_cross":
        return 1.0
    if crossover == "death_cross":
        return -1.0

    # Fall back to histogram direction
    if trend == "bullish":
        return 0.5
    if trend == "bearish":
        return -0.5

    # Check recent histogram slope
    if len(histogram) >= 3:
        recent = histogram[-3:]
        if all(recent[i] > recent[i - 1] for i in range(1, len(recent))):
            return 0.3
        if all(recent[i] < recent[i - 1] for i in range(1, len(recent))):
            return -0.3

    return 0.0


def _score_trend(closes: list[float], highs: list[float], lows: list[float]) -> float:
    """Score from -1 to +1 based on trend classification."""
    if len(closes) < 20:
        return 0.0

    trend = classify_trend(closes, highs, lows)
    classification = trend.get("classification", "sideways")

    if classification == "uptrend":
        return 1.0
    if classification == "downtrend":
        return -1.0
    return 0.0


def _score_institutional(
    symbol: str, market: str, price_data: list[dict]
) -> float:
    """Score from -1 to +1 based on institutional fund flow."""
    try:
        fund_flow_df = get_fund_flow(symbol=symbol, market=market)
        if fund_flow_df is None or fund_flow_df.empty:
            return 0.0

        inst = analyze_institutional(fund_flow_df, price_data or [])
        signal = inst.get("signal", "neutral")

        if signal == "accumulating":
            return 1.0
        if signal == "distributing":
            return -1.0
        return 0.0
    except Exception:
        logger.warning("Could not compute institutional score for %s", symbol)
        return 0.0


def _score_volume(price_data: Optional[list[dict]]) -> float:
    """Score from -1 to +1 based on volume-price relationship."""
    if not price_data or len(price_data) < 5:
        return 0.0

    vol = analyze_volume(price_data)
    status = vol.get("status", "normal")
    direction = vol.get("price_direction", "flat")

    score_map = {
        ("volume_expansion", "up"): 1.0,
        ("volume_expansion", "down"): -1.0,
        ("volume_contraction", "down"): 0.3,
        ("volume_contraction", "up"): -0.3,
    }
    return score_map.get((status, direction), 0.0)


def _score_valuation(stock_info: dict) -> float:
    """Score from -1 to +1 based on PE ratio vs typical average."""
    pe = stock_info.get("pe_ratio")
    if pe is None or pe <= 0:
        return 0.0

    if pe < TYPICAL_PE * 0.8:
        return 1.0
    if pe > TYPICAL_PE * 1.2:
        return -1.0
    return 0.0


def _score_rsi(closes: list[float]) -> float:
    """Score from -1 to +1 based on RSI levels."""
    if len(closes) < 15:
        return 0.0

    rsi_values = compute_rsi(closes, period=14)
    if not rsi_values:
        return 0.0

    latest_rsi = rsi_values[-1]
    if latest_rsi < 30:
        return 1.0  # oversold => bullish signal
    if latest_rsi > 70:
        return -1.0  # overbought => bearish signal
    return 0.0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _direction_label(score: float) -> str:
    """Map a numeric score to a direction label."""
    if score > 0.1:
        return "buy"
    if score < -0.1:
        return "sell"
    return "neutral"


def _build_summary(
    action: str, confidence: float, score: float, reasons: list[dict]
) -> str:
    """Build a Chinese-language recommendation summary."""
    action_map = {"buy": "买入", "sell": "卖出", "hold": "持有观望"}
    action_cn = action_map.get(action, "观望")

    confidence_pct = round(confidence * 100, 1)

    # Collect bullish and bearish factors
    bullish = [r["factor"] for r in reasons if r["score"] > 0.1]
    bearish = [r["factor"] for r in reasons if r["score"] < -0.1]

    parts: list[str] = []
    parts.append(f"综合评分 {score:+.2f}，建议【{action_cn}】，置信度 {confidence_pct}%。")

    if bullish:
        parts.append(f"利多因素：{'、'.join(bullish)}。")
    if bearish:
        parts.append(f"利空因素：{'、'.join(bearish)}。")
    if not bullish and not bearish:
        parts.append("当前各项指标信号中性，建议继续观察。")

    return "".join(parts)
