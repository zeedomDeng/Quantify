"""Technical analysis algorithms for stock data.

All functions use numpy/pandas for efficient computation and handle edge cases
such as insufficient data points, empty inputs, and NaN values.
"""

import numpy as np
import pandas as pd


def compute_ema(data: list[float], span: int) -> list[float]:
    """Compute Exponential Moving Average.

    Args:
        data: List of numeric values (e.g. closing prices).
        span: EMA period (window size).

    Returns:
        List of EMA values with the same length as input.
        Leading values where there is insufficient data are forward-filled
        from the first available EMA value.
    """
    if not data or span <= 0:
        return []

    series = pd.Series(data, dtype=float)
    ema = series.ewm(span=span, adjust=False).mean()
    return ema.tolist()


def compute_macd(closes: list[float]) -> dict:
    """Compute MACD indicator (12, 26, 9).

    Args:
        closes: List of closing prices (oldest first).

    Returns:
        Dictionary with keys:
        - dif: list[float]        (MACD line = EMA12 - EMA26)
        - dea: list[float]        (Signal line = EMA(DIF, 9))
        - histogram: list[float]  (2 * (DIF - DEA))
        - trend: 'bullish' | 'bearish' | 'neutral'
        - crossover: 'golden_cross' | 'death_cross' | None
        - crossover_date: str | None  (index of crossover, as string)
    """
    empty = {
        "dif": [],
        "dea": [],
        "histogram": [],
        "trend": "neutral",
        "crossover": None,
        "crossover_date": None,
    }

    if not closes or len(closes) < 26:
        return empty

    ema12 = compute_ema(closes, 12)
    ema26 = compute_ema(closes, 26)

    dif = [e12 - e26 for e12, e26 in zip(ema12, ema26)]
    dea = compute_ema(dif, 9)
    histogram = [2.0 * (d - s) for d, s in zip(dif, dea)]

    # Determine trend from latest values
    latest_dif = dif[-1]
    latest_dea = dea[-1]

    if latest_dif > latest_dea and latest_dif > 0:
        trend = "bullish"
    elif latest_dif < latest_dea and latest_dif < 0:
        trend = "bearish"
    else:
        trend = "neutral"

    # Detect most recent crossover (scan from end)
    crossover = None
    crossover_date = None
    for i in range(len(dif) - 1, 0, -1):
        prev_diff = dif[i - 1] - dea[i - 1]
        curr_diff = dif[i] - dea[i]
        if prev_diff <= 0 < curr_diff:
            crossover = "golden_cross"
            crossover_date = str(i)
            break
        elif prev_diff >= 0 > curr_diff:
            crossover = "death_cross"
            crossover_date = str(i)
            break

    return {
        "dif": dif,
        "dea": dea,
        "histogram": histogram,
        "trend": trend,
        "crossover": crossover,
        "crossover_date": crossover_date,
    }


def compute_rsi(closes: list[float], period: int = 14) -> list[float]:
    """Compute Relative Strength Index.

    Uses the standard Wilder smoothing method (exponential moving average
    of gains and losses).

    Args:
        closes: List of closing prices (oldest first).
        period: RSI look-back period (default 14).

    Returns:
        List of RSI values with the same length as input.
        The first ``period`` values are NaN-padded (set to 50.0 as neutral).
    """
    if not closes or len(closes) < period + 1:
        return [50.0] * len(closes) if closes else []

    arr = np.array(closes, dtype=float)
    deltas = np.diff(arr)

    gains = np.where(deltas > 0, deltas, 0.0)
    losses = np.where(deltas < 0, -deltas, 0.0)

    # Wilder smoothing: first value is SMA, subsequent use exponential
    avg_gain = np.mean(gains[:period])
    avg_loss = np.mean(losses[:period])

    rsi_values = [50.0] * period  # pad initial values

    for i in range(period, len(deltas)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period

        if avg_loss == 0:
            rsi_values.append(100.0)
        else:
            rs = avg_gain / avg_loss
            rsi_values.append(100.0 - 100.0 / (1.0 + rs))

    # The first RSI value at index `period` corresponds to close at index `period`
    # We need total length = len(closes), currently have period + (len(deltas)-period) = len(deltas) = len(closes)-1
    # Prepend one more neutral value
    rsi_values.insert(0, 50.0)

    return rsi_values[: len(closes)]


def compute_moving_averages(closes: list[float]) -> dict:
    """Compute simple moving averages: MA5, MA10, MA20, MA60.

    Args:
        closes: List of closing prices (oldest first).

    Returns:
        Dictionary with keys 'ma5', 'ma10', 'ma20', 'ma60', each a list
        of float values (None where insufficient data).
    """
    result = {}
    series = pd.Series(closes, dtype=float) if closes else pd.Series(dtype=float)

    for window, key in [(5, "ma5"), (10, "ma10"), (20, "ma20"), (60, "ma60")]:
        if len(series) < window:
            result[key] = [None] * len(series)
        else:
            ma = series.rolling(window=window).mean()
            result[key] = [None if pd.isna(v) else round(v, 4) for v in ma.tolist()]

    return result


def compute_bollinger_bands(
    closes: list[float], period: int = 20, num_std: int = 2
) -> dict:
    """Compute Bollinger Bands.

    Args:
        closes: List of closing prices.
        period: Moving average period (default 20).
        num_std: Number of standard deviations (default 2).

    Returns:
        Dictionary with keys 'upper', 'middle', 'lower', each a list of floats.
    """
    if not closes:
        return {"upper": [], "middle": [], "lower": []}

    series = pd.Series(closes, dtype=float)
    middle = series.rolling(window=period).mean()
    std = series.rolling(window=period).std(ddof=0)

    upper = middle + num_std * std
    lower = middle - num_std * std

    def _to_list(s: pd.Series) -> list:
        return [None if pd.isna(v) else round(v, 4) for v in s.tolist()]

    return {
        "upper": _to_list(upper),
        "middle": _to_list(middle),
        "lower": _to_list(lower),
    }


def compute_adx(
    highs: list[float], lows: list[float], closes: list[float], period: int = 14
) -> float:
    """Compute Average Directional Index (Wilder's ADX).

    Args:
        highs: List of high prices.
        lows: List of low prices.
        closes: List of closing prices.
        period: Look-back period (default 14).

    Returns:
        The latest ADX value (0-100). Returns 0.0 if insufficient data.
    """
    n = len(closes)
    if n < period * 2 + 1:
        return 0.0

    high = np.array(highs, dtype=float)
    low = np.array(lows, dtype=float)
    close = np.array(closes, dtype=float)

    # True Range
    tr1 = high[1:] - low[1:]
    tr2 = np.abs(high[1:] - close[:-1])
    tr3 = np.abs(low[1:] - close[:-1])
    tr = np.maximum(tr1, np.maximum(tr2, tr3))

    # Directional Movement
    up_move = high[1:] - high[:-1]
    down_move = low[:-1] - low[1:]

    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)

    # Wilder smoothing for TR, +DM, -DM
    atr = np.zeros(len(tr))
    atr[period - 1] = np.mean(tr[:period])
    for i in range(period, len(tr)):
        atr[i] = (atr[i - 1] * (period - 1) + tr[i]) / period

    smooth_plus_dm = np.zeros(len(plus_dm))
    smooth_plus_dm[period - 1] = np.mean(plus_dm[:period])
    for i in range(period, len(plus_dm)):
        smooth_plus_dm[i] = (smooth_plus_dm[i - 1] * (period - 1) + plus_dm[i]) / period

    smooth_minus_dm = np.zeros(len(minus_dm))
    smooth_minus_dm[period - 1] = np.mean(minus_dm[:period])
    for i in range(period, len(minus_dm)):
        smooth_minus_dm[i] = (
            smooth_minus_dm[i - 1] * (period - 1) + minus_dm[i]
        ) / period

    # +DI and -DI
    plus_di = np.zeros(len(tr))
    minus_di = np.zeros(len(tr))
    for i in range(period - 1, len(tr)):
        if atr[i] != 0:
            plus_di[i] = 100.0 * smooth_plus_dm[i] / atr[i]
            minus_di[i] = 100.0 * smooth_minus_dm[i] / atr[i]

    # DX
    dx = np.zeros(len(tr))
    for i in range(period - 1, len(tr)):
        di_sum = plus_di[i] + minus_di[i]
        if di_sum != 0:
            dx[i] = 100.0 * abs(plus_di[i] - minus_di[i]) / di_sum

    # ADX: Wilder smoothing of DX
    adx_start = 2 * period - 1
    if adx_start >= len(dx):
        return 0.0

    adx = np.zeros(len(dx))
    adx[adx_start] = np.mean(dx[period - 1 : adx_start + 1])
    for i in range(adx_start + 1, len(dx)):
        adx[i] = (adx[i - 1] * (period - 1) + dx[i]) / period

    return float(np.clip(adx[-1], 0, 100))


def _find_zigzag_pivots(
    highs: list[float], lows: list[float], threshold: float = 0.05
) -> tuple[list[tuple[int, float]], list[tuple[int, float]]]:
    """Find zigzag peaks and troughs.

    Args:
        highs: High prices.
        lows: Low prices.
        threshold: Minimum percentage move to register a new pivot (default 5%).

    Returns:
        (peaks, troughs) where each is a list of (index, price) tuples.
    """
    if len(highs) < 3:
        return [], []

    high = np.array(highs, dtype=float)
    low = np.array(lows, dtype=float)

    peaks: list[tuple[int, float]] = []
    troughs: list[tuple[int, float]] = []

    # Start with the first bar
    last_pivot_type = None  # 'peak' or 'trough'
    last_peak_idx, last_peak_val = 0, high[0]
    last_trough_idx, last_trough_val = 0, low[0]

    for i in range(1, len(high)):
        if high[i] > last_peak_val:
            last_peak_idx, last_peak_val = i, high[i]
        if low[i] < last_trough_val:
            last_trough_idx, last_trough_val = i, low[i]

        # Check for a new trough (price dropped threshold% from last peak)
        if last_peak_val > 0 and (last_peak_val - low[i]) / last_peak_val >= threshold:
            if last_pivot_type != "peak":
                # Record a peak at the highest point since last trough
                peaks.append((last_peak_idx, last_peak_val))
                last_pivot_type = "peak"
            elif high[i] < last_peak_val:
                peaks.append((last_peak_idx, last_peak_val))
                last_pivot_type = "peak"
                last_trough_idx, last_trough_val = i, low[i]

        # Check for a new peak (price rose threshold% from last trough)
        if last_trough_val > 0 and (high[i] - last_trough_val) / last_trough_val >= threshold:
            if last_pivot_type != "trough":
                troughs.append((last_trough_idx, last_trough_val))
                last_pivot_type = "trough"
            elif low[i] > last_trough_val:
                troughs.append((last_trough_idx, last_trough_val))
                last_pivot_type = "trough"
                last_peak_idx, last_peak_val = i, high[i]

    return peaks, troughs


def classify_trend(
    closes: list[float], highs: list[float], lows: list[float]
) -> dict:
    """Classify the overall market trend.

    Args:
        closes: Closing prices (oldest first).
        highs: High prices.
        lows: Low prices.

    Returns:
        Dictionary with:
        - classification: 'uptrend' | 'downtrend' | 'sideways'
        - ma_alignment: 'bullish' | 'bearish' | 'mixed'
        - support: float (recent support level)
        - resistance: float (recent resistance level)
        - strength: int (0-100, ADX-based trend strength)
    """
    default = {
        "classification": "sideways",
        "ma_alignment": "mixed",
        "support": 0.0,
        "resistance": 0.0,
        "strength": 0,
    }

    if not closes or len(closes) < 20:
        if closes:
            default["support"] = float(min(lows[-20:] if len(lows) >= 20 else lows))
            default["resistance"] = float(max(highs[-20:] if len(highs) >= 20 else highs))
        return default

    # 1. MA alignment
    mas = compute_moving_averages(closes)
    # Use latest non-None values
    latest = {}
    for key in ["ma5", "ma10", "ma20", "ma60"]:
        vals = [v for v in mas[key] if v is not None]
        latest[key] = vals[-1] if vals else None

    if all(latest[k] is not None for k in ["ma5", "ma10", "ma20", "ma60"]):
        if latest["ma5"] > latest["ma10"] > latest["ma20"] > latest["ma60"]:
            ma_alignment = "bullish"
        elif latest["ma5"] < latest["ma10"] < latest["ma20"] < latest["ma60"]:
            ma_alignment = "bearish"
        else:
            ma_alignment = "mixed"
    elif all(latest[k] is not None for k in ["ma5", "ma10", "ma20"]):
        if latest["ma5"] > latest["ma10"] > latest["ma20"]:
            ma_alignment = "bullish"
        elif latest["ma5"] < latest["ma10"] < latest["ma20"]:
            ma_alignment = "bearish"
        else:
            ma_alignment = "mixed"
    else:
        ma_alignment = "mixed"

    # 2. Higher-highs / lower-lows using zigzag
    peaks, troughs = _find_zigzag_pivots(highs, lows, threshold=0.05)

    hh_ll = "sideways"
    if len(peaks) >= 2 and len(troughs) >= 2:
        recent_peaks = peaks[-3:] if len(peaks) >= 3 else peaks
        recent_troughs = troughs[-3:] if len(troughs) >= 3 else troughs

        peaks_rising = all(
            recent_peaks[i][1] > recent_peaks[i - 1][1]
            for i in range(1, len(recent_peaks))
        )
        troughs_rising = all(
            recent_troughs[i][1] > recent_troughs[i - 1][1]
            for i in range(1, len(recent_troughs))
        )
        peaks_falling = all(
            recent_peaks[i][1] < recent_peaks[i - 1][1]
            for i in range(1, len(recent_peaks))
        )
        troughs_falling = all(
            recent_troughs[i][1] < recent_troughs[i - 1][1]
            for i in range(1, len(recent_troughs))
        )

        if peaks_rising and troughs_rising:
            hh_ll = "uptrend"
        elif peaks_falling and troughs_falling:
            hh_ll = "downtrend"

    # Combine MA alignment and HH/LL analysis
    if ma_alignment == "bullish" and hh_ll in ("uptrend", "sideways"):
        classification = "uptrend"
    elif ma_alignment == "bearish" and hh_ll in ("downtrend", "sideways"):
        classification = "downtrend"
    elif hh_ll != "sideways":
        classification = hh_ll
    elif ma_alignment != "mixed":
        classification = "uptrend" if ma_alignment == "bullish" else "downtrend"
    else:
        classification = "sideways"

    # 3. Support and resistance from recent 20 days
    recent_lows = lows[-20:]
    recent_highs = highs[-20:]
    support = float(min(recent_lows)) if recent_lows else 0.0
    resistance = float(max(recent_highs)) if recent_highs else 0.0

    # 4. ADX for trend strength
    adx_value = compute_adx(highs, lows, closes, period=14)
    strength = int(np.clip(adx_value, 0, 100))

    return {
        "classification": classification,
        "ma_alignment": ma_alignment,
        "support": round(support, 4),
        "resistance": round(resistance, 4),
        "strength": strength,
    }
