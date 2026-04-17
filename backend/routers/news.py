from fastapi import APIRouter, Query

from models.schemas import NewsItem, NewsResponse
from services.news_data import get_stock_news

router = APIRouter(prefix="/stock", tags=["news"])


@router.get("/{symbol}/news", response_model=NewsResponse)
def stock_news(
    symbol: str,
    market: str = Query("a", description="Market: 'a' or 'hk'"),
    limit: int = Query(20, ge=1, le=100, description="Max number of news items"),
) -> NewsResponse:
    """Get latest news for a stock."""
    data = get_stock_news(symbol=symbol, market=market, limit=limit)
    items = [NewsItem(**d) for d in data]
    return NewsResponse(code=symbol, data=items)
