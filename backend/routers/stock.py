from fastapi import APIRouter, HTTPException, Query

from models.schemas import PriceData, PriceResponse, StockInfo
from services.stock_data import get_stock_info, get_stock_price

router = APIRouter(prefix="/stock", tags=["stock"])


@router.get("/{symbol}/price", response_model=PriceResponse)
def stock_price(
    symbol: str,
    market: str = Query("a", description="Market: 'a' or 'hk'"),
    period: str = Query("daily", description="Period: daily, weekly, monthly"),
    start_date: str = Query("", description="Start date YYYYMMDD"),
    end_date: str = Query("", description="End date YYYYMMDD"),
    adjust: str = Query("qfq", description="Adjust: qfq, hfq, or empty"),
) -> PriceResponse:
    """Get historical price data for a stock."""
    data = get_stock_price(
        symbol=symbol,
        market=market,
        period=period,
        start_date=start_date,
        end_date=end_date,
        adjust=adjust,
    )
    price_items = [PriceData(**d) for d in data]
    return PriceResponse(code=symbol, market=market, period=period, data=price_items)


@router.get("/{symbol}/info", response_model=StockInfo)
def stock_info(
    symbol: str,
    market: str = Query("a", description="Market: 'a' or 'hk'"),
) -> StockInfo:
    """Get basic information about a stock."""
    info = get_stock_info(symbol=symbol, market=market)
    if not info:
        raise HTTPException(status_code=404, detail=f"Stock {symbol} not found")
    return StockInfo(**info)
