"""Volume analysis algorithms for stock data."""

import numpy as np


def analyze_volume(price_data: list[dict]) -> dict:
    """Analyze volume patterns and correlate with price movements.

    Args:
        price_data: List of price data dicts, each with keys:
            date, close, volume, change_pct.
            Data should be sorted oldest-first.

    Returns:
        Dictionary with:
        - status: 'volume_expansion' | 'volume_contraction' | 'normal'
        - price_direction: 'up' | 'down' | 'flat'
        - interpretation: str (Chinese description of volume-price pattern)
        - avg_volume_5d: float
        - avg_volume_20d: float
        - volume_ratio: float (5d avg / 20d avg)
        - recent_data: list[dict] (last 10 days detail)
    """
    default = {
        "status": "normal",
        "price_direction": "flat",
        "interpretation": "数据不足，无法分析",
        "avg_volume_5d": 0.0,
        "avg_volume_20d": 0.0,
        "volume_ratio": 1.0,
        "recent_data": [],
    }

    if not price_data or len(price_data) < 5:
        return default

    # Extract volumes and closes
    volumes = [float(d.get("volume", 0)) for d in price_data]
    closes = [float(d.get("close", 0)) for d in price_data]

    # Calculate averages
    vol_arr = np.array(volumes, dtype=float)
    avg_volume_5d = float(np.mean(vol_arr[-5:])) if len(vol_arr) >= 5 else float(np.mean(vol_arr))
    avg_volume_20d = (
        float(np.mean(vol_arr[-20:])) if len(vol_arr) >= 20 else float(np.mean(vol_arr))
    )

    # Volume ratio
    volume_ratio = avg_volume_5d / avg_volume_20d if avg_volume_20d > 0 else 1.0

    # Determine volume status
    if volume_ratio > 1.3:
        status = "volume_expansion"
    elif volume_ratio < 0.7:
        status = "volume_contraction"
    else:
        status = "normal"

    # Price direction: compare latest close vs close 5 days ago
    if len(closes) >= 6:
        price_change = (closes[-1] - closes[-6]) / closes[-6] if closes[-6] != 0 else 0
    else:
        price_change = (closes[-1] - closes[0]) / closes[0] if closes[0] != 0 else 0

    if price_change > 0.01:
        price_direction = "up"
    elif price_change < -0.01:
        price_direction = "down"
    else:
        price_direction = "flat"

    # Chinese interpretation based on volume-price combination
    interpretations = {
        ("volume_expansion", "up"): "放量上涨，多头力量强劲，市场情绪积极，关注成交量持续性",
        ("volume_expansion", "down"): "放量下跌，空头力量占优，可能存在恐慌抛售，建议谨慎观望",
        ("volume_expansion", "flat"): "放量横盘，多空分歧加大，可能酝酿方向选择，关注后续突破方向",
        ("volume_contraction", "up"): "缩量上涨，上涨动能不足，可能面临回调压力，需警惕量价背离",
        ("volume_contraction", "down"): "缩量下跌，抛压减轻，下跌动能减弱，可能接近阶段底部",
        ("volume_contraction", "flat"): "缩量横盘，市场观望情绪浓厚，等待新的催化因素出现",
        ("normal", "up"): "量能正常伴随上涨，走势健康，关注是否能持续放量突破",
        ("normal", "down"): "量能正常伴随下跌，属于正常调整，关注支撑位附近表现",
        ("normal", "flat"): "量价平稳，市场处于整理阶段，等待趋势明确",
    }
    interpretation = interpretations.get(
        (status, price_direction), "市场表现正常，继续观察"
    )

    # Recent data: last 10 days
    recent_count = min(10, len(price_data))
    recent_data = []
    for d in price_data[-recent_count:]:
        vol = float(d.get("volume", 0))
        is_expansion = vol > avg_volume_20d * 1.3 if avg_volume_20d > 0 else False
        recent_data.append(
            {
                "date": d.get("date", ""),
                "volume": vol,
                "price_change": float(d.get("change_pct", 0) or 0),
                "is_expansion": is_expansion,
            }
        )

    return {
        "status": status,
        "price_direction": price_direction,
        "interpretation": interpretation,
        "avg_volume_5d": round(avg_volume_5d, 2),
        "avg_volume_20d": round(avg_volume_20d, 2),
        "volume_ratio": round(volume_ratio, 4),
        "recent_data": recent_data,
    }
