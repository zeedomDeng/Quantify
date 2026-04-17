"""Institutional (fund flow) analysis algorithms."""

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def analyze_institutional(
    fund_flow_df: pd.DataFrame, price_data: list[dict]
) -> dict:
    """Analyze institutional buying/selling patterns from fund-flow data.

    Args:
        fund_flow_df: DataFrame from AKShare's stock_individual_fund_flow.
            Expected columns include:
            - 日期
            - 主力净流入-净额
            - 大单净流入-净额 (optional)
            - 超大单净流入-净额 (optional)
        price_data: List of price dicts (for context; currently used for
            participation rate calculation).

    Returns:
        Dictionary with:
        - net_inflow_5d: float (5-day rolling sum of main net inflow)
        - net_inflow_20d: float (20-day rolling sum of main net inflow)
        - signal: 'accumulating' | 'distributing' | 'neutral'
        - large_order_signal: 'strong_buy' | 'strong_sell' | None
        - participation_rate: float | None
        - details: str (Chinese description of institutional activity)
    """
    default = {
        "net_inflow_5d": 0.0,
        "net_inflow_20d": 0.0,
        "signal": "neutral",
        "large_order_signal": None,
        "participation_rate": None,
        "details": "资金流向数据不足，无法分析",
    }

    if fund_flow_df is None or fund_flow_df.empty:
        return default

    df = fund_flow_df.copy()

    # Locate the main net inflow column
    main_col = None
    super_large_col = None
    for col in df.columns:
        col_str = str(col)
        if "主力净流入" in col_str and "净额" in col_str and "占比" not in col_str:
            main_col = col
        if "超大单净流入" in col_str and "净额" in col_str and "占比" not in col_str:
            super_large_col = col

    if main_col is None:
        logger.warning("Could not find 主力净流入-净额 column in fund flow data")
        return default

    try:
        # Convert to numeric, coerce errors
        df[main_col] = pd.to_numeric(df[main_col], errors="coerce").fillna(0.0)

        main_values = df[main_col].values.astype(float)

        if len(main_values) == 0:
            return default

        # 5-day and 20-day rolling sums
        net_inflow_5d = float(np.sum(main_values[-5:])) if len(main_values) >= 5 else float(np.sum(main_values))
        net_inflow_20d = (
            float(np.sum(main_values[-20:])) if len(main_values) >= 20 else float(np.sum(main_values))
        )

        # Determine signal based on rolling sums and trend
        # Check if the 5-day trend is rising (compare last 5 days sum vs previous 5 days)
        if len(main_values) >= 10:
            prev_5d = float(np.sum(main_values[-10:-5]))
            trend_rising = net_inflow_5d > prev_5d
            trend_falling = net_inflow_5d < prev_5d
        else:
            trend_rising = net_inflow_5d > 0
            trend_falling = net_inflow_5d < 0

        if net_inflow_5d > 0 and net_inflow_20d > 0 and trend_rising:
            signal = "accumulating"
        elif net_inflow_5d < 0 and net_inflow_20d < 0 and trend_falling:
            signal = "distributing"
        else:
            signal = "neutral"

        # Large order detection: check 超大单
        large_order_signal = None
        if super_large_col is not None:
            df[super_large_col] = pd.to_numeric(df[super_large_col], errors="coerce").fillna(0.0)
            super_large_values = df[super_large_col].values.astype(float)

            if len(super_large_values) >= 5:
                avg_super_large = float(np.mean(np.abs(super_large_values)))
                if avg_super_large > 0:
                    recent_5 = super_large_values[-5:]
                    # Count days where super-large order exceeds 2x average
                    strong_buy_days = np.sum(recent_5 > 2 * avg_super_large)
                    strong_sell_days = np.sum(recent_5 < -2 * avg_super_large)

                    if strong_buy_days >= 3:
                        large_order_signal = "strong_buy"
                    elif strong_sell_days >= 3:
                        large_order_signal = "strong_sell"

        # Participation rate: main inflow as percentage of total turnover
        participation_rate = None
        if price_data and len(price_data) >= 5:
            recent_turnover = sum(
                float(d.get("turnover", 0) or 0) for d in price_data[-5:]
            )
            if recent_turnover > 0:
                participation_rate = round(
                    abs(net_inflow_5d) / recent_turnover * 100, 2
                )

        # Generate Chinese description
        if signal == "accumulating":
            details = (
                f"主力资金持续流入，近5日净流入{_format_amount(net_inflow_5d)}，"
                f"近20日净流入{_format_amount(net_inflow_20d)}，"
                "主力呈现吸筹态势，后市看好"
            )
        elif signal == "distributing":
            details = (
                f"主力资金持续流出，近5日净流出{_format_amount(abs(net_inflow_5d))}，"
                f"近20日净流出{_format_amount(abs(net_inflow_20d))}，"
                "主力呈现派发态势，建议谨慎"
            )
        else:
            details = (
                f"主力资金方向不明确，近5日净{'流入' if net_inflow_5d >= 0 else '流出'}"
                f"{_format_amount(abs(net_inflow_5d))}，"
                f"近20日净{'流入' if net_inflow_20d >= 0 else '流出'}"
                f"{_format_amount(abs(net_inflow_20d))}，建议观望"
            )

        if large_order_signal == "strong_buy":
            details += "。超大单近期频繁大额买入，机构买入信号强烈"
        elif large_order_signal == "strong_sell":
            details += "。超大单近期频繁大额卖出，机构抛售信号明显"

        return {
            "net_inflow_5d": round(net_inflow_5d, 2),
            "net_inflow_20d": round(net_inflow_20d, 2),
            "signal": signal,
            "large_order_signal": large_order_signal,
            "participation_rate": participation_rate,
            "details": details,
        }

    except Exception:
        logger.exception("Error analyzing institutional fund flow")
        return default


def _format_amount(amount: float) -> str:
    """Format a monetary amount in Chinese units (wan / yi)."""
    abs_amount = abs(amount)
    if abs_amount >= 1e8:
        return f"{abs_amount / 1e8:.2f}亿元"
    elif abs_amount >= 1e4:
        return f"{abs_amount / 1e4:.2f}万元"
    else:
        return f"{abs_amount:.2f}元"
