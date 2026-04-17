from fastapi import APIRouter, Query

from models.schemas import SearchResult
from services.stock_data import search_stocks

router = APIRouter(tags=["search"])


@router.get("/search", response_model=list[SearchResult])
def search(
    q: str = Query(..., min_length=1, description="Search query (code or name)"),
    market: str = Query("a", description="Market: 'a' for A-shares, 'hk' for HK"),
) -> list[SearchResult]:
    """Search stocks by code prefix or name substring."""
    results = search_stocks(query=q, market=market)
    return [SearchResult(**r) for r in results]
